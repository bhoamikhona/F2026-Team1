"""Run the fixed exploratory half-scale experiment, without refitting settings."""

import argparse
import csv
from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import subprocess

import cv2
import numpy as np
from PIL import Image
from sklearn.metrics import roc_auc_score
import torch

from calibrate_models import PROJECT_ROOT, file_sha256
from calibrate_shared_models import load_model, checkpoint_path
from external_metrics import calculate_metrics, probabilities, bootstrap_indices
from fundus_dataset import get_validation_transform

FROZEN = PROJECT_ROOT / "results/external/frozen_run_20261030"
SETTINGS = PROJECT_ROOT / "results/calibration/frozen_settings.json"
DATASETS = {"ACRIMA": ("acrima_labels.csv", 705), "ORIGA": ("origa_labels.csv", 650)}


def half_scale(image):
    """Reduce the complete RGB image and pad it; preserve the original array."""
    if image.shape != (512, 512, 3) or image.dtype != np.uint8:
        raise ValueError("Expected 512x512 uint8 RGB input")
    output = np.zeros_like(image)
    output[128:384, 128:384] = cv2.resize(image, (256, 256), interpolation=cv2.INTER_AREA)
    return output


def paired_auc_interval(labels, original, changed):
    """Use the same resampled image indices for both conditions."""
    labels, original, changed = map(np.asarray, (labels, original, changed))
    draws, _ = bootstrap_indices(labels, replicates=2000, seed=42)
    differences = [roc_auc_score(labels[i], changed[i]) - roc_auc_score(labels[i], original[i])
                   for i in draws]
    return np.quantile(differences, [0.025, 0.975]).tolist()


def infer(model, rows, changed):
    """Score original or transformed inputs with the existing normalization."""
    transform = get_validation_transform()
    output = []
    with torch.inference_mode():
        for start in range(0, len(rows), 8):
            batch = []
            for row in rows[start:start + 8]:
                with Image.open(PROJECT_ROOT / row['processed']) as image:
                    rgb = np.asarray(image.convert('RGB'))
                if rgb.shape != (512, 512, 3):
                    raise ValueError("Unexpected processed image size")
                batch.append(transform(Image.fromarray(half_scale(rgb) if changed else rgb)))
            _, glaucoma = model(torch.stack(batch))
            values = glaucoma.reshape(-1)
            if len(values) != len(batch) or not torch.isfinite(values).all():
                raise ValueError("Invalid model output")
            output.extend(values.tolist())
            if start % 128 == 0:
                print(f"  {'half-scale' if changed else 'original'}: {len(output)}/{len(rows)}", flush=True)
    return np.asarray(output)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = dict(status='running', started_utc=datetime.now(timezone.utc).isoformat(),
                    exploratory=True, seed=42, model_kind='shared', device='cpu', threads=4,
                    batch_size=8, transformation='256x256 INTER_AREA RGB, centered black 512 canvas',
                    bootstrap=dict(replicates=2000, seed=42, unit='image', paired=True),
                    commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=PROJECT_ROOT, text=True).strip(),
                    versions={name: importlib.metadata.version(name) for name in
                              ['torch', 'torchvision', 'numpy', 'pillow', 'opencv-python', 'scikit-learn']},
                    hashes={})
    mp = args.output / 'manifest.json'
    write_json(mp, manifest)
    try:
        saved_manifest = json.loads((FROZEN / 'run_manifest.json').read_text())
        hashes = manifest['hashes']
        def fingerprint(path):
            value = file_sha256(path)
            hashes[path.relative_to(PROJECT_ROOT).as_posix()] = value
            return value
        if fingerprint(SETTINGS) != saved_manifest['settings_sha256']:
            raise ValueError('Frozen settings changed')
        settings = json.loads(SETTINGS.read_text())
        selected = [r for r in settings['runs'] if (r['model_kind'], r['seed'], r['disease']) == ('shared', 42, 'glaucoma')]
        if len(selected) != 1:
            raise ValueError('Expected one shared seed-42 glaucoma setting')
        s = selected[0]
        metric_settings = dict(scale=s['scale'], offset=s['offset'], threshold=s['threshold'], margin=s['uncertain_margin'])
        with (FROZEN / 'predictions.csv').open(newline='') as f:
            saved = [r for r in csv.DictReader(f) if (r['model_kind'], r['seed'], r['disease']) == ('shared', '42', 'glaucoma')]
        fingerprint(FROZEN / 'predictions.csv')
        for name in ['investigate_acrima_scale.py', 'fundus_dataset.py', 'dual_model.py',
                     'resnet_backbone.py', 'external_metrics.py', 'calibrate_shared_models.py']:
            fingerprint(PROJECT_ROOT / 'scripts' / name)
        fingerprint(PROJECT_ROOT / 'documents/evaluation/acrima_investigation.md')
        fingerprint(checkpoint_path(42))
        torch.set_num_threads(4)
        model, _ = load_model(42)
        summaries = []
        with (args.output / 'predictions.csv').open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['dataset', 'path', 'label', 'condition', 'raw_logit', 'probability', 'decision'])
            writer.writeheader()
            for dataset, (filename, expected) in DATASETS.items():
                print(dataset, flush=True)
                label_path = PROJECT_ROOT / 'labels/external' / filename
                if fingerprint(label_path) != saved_manifest['input_sha256'][label_path.relative_to(PROJECT_ROOT).as_posix()]:
                    raise ValueError('Labels changed')
                with label_path.open(newline='') as lf:
                    rows = list(csv.DictReader(lf))
                lookup = {r['path']: r for r in saved if r['dataset'] == dataset}
                if len(rows) != expected or len({r['path'] for r in rows}) != expected or set(lookup) != {r['path'] for r in rows}:
                    raise ValueError('Missing or duplicate image paths')
                for row in rows:
                    if row['split'] != 'test' or int(row['glaucoma']) != int(lookup[row['path']]['label']):
                        raise ValueError('Labels do not match saved predictions')
                    row['processed'] = Path('Preprocessed', *Path(row['path']).parts[1:]).as_posix()
                    if fingerprint(PROJECT_ROOT / row['processed']) != saved_manifest['input_sha256'][row['processed']]:
                        raise ValueError('Processed image changed')
                labels = np.array([int(r['glaucoma']) for r in rows])
                original = infer(model, rows, False)
                error = float(np.max(np.abs(original - [float(lookup[r['path']]['raw_logit']) for r in rows])))
                if error > 1e-4:
                    raise ValueError(f'Baseline reproduction failed: {error}')
                changed = infer(model, rows, True)
                result = dict(dataset=dataset, baseline_max_logit_difference=error, conditions={})
                for condition, logits in [('original', original), ('half_scale', changed)]:
                    metrics, _ = calculate_metrics(labels, logits, **metric_settings)
                    result['conditions'][condition] = metrics[1]
                    probs = probabilities(s['scale'] * logits + s['offset'])
                    for row, logit, p in zip(rows, logits, probs, strict=True):
                        decision = 'Uncertain, refer' if abs(p-s['threshold']) <= s['uncertain_margin'] else 'Refer' if p >= s['threshold'] else 'No concern'
                        writer.writerow(dict(dataset=dataset, path=row['path'], label=row['glaucoma'],
                                             condition=condition, raw_logit=float(logit), probability=float(p), decision=decision))
                    f.flush()
                result['auroc_difference'] = result['conditions']['half_scale']['auroc'] - result['conditions']['original']['auroc']
                result['auroc_difference_ci95'] = paired_auc_interval(labels, original, changed)
                summaries.append(result)
                write_json(args.output / 'summary.json', summaries)
                print(dataset, 'AUROC difference:', result['auroc_difference'], flush=True)
        manifest.update(status='complete', finished_utc=datetime.now(timezone.utc).isoformat())
    except Exception as exc:
        manifest.update(status='failed', error=str(exc))
        raise
    finally:
        write_json(mp, manifest)


if __name__ == '__main__':
    main()
