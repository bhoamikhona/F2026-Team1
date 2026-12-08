"""Replicate the fixed half-scale experiment on all six released glaucoma models.

Plan: "Fixed seed replication plan for the half-scale experiment" in
documents/evaluation/acrima_investigation.md. Exploratory; no settings are
fitted and no frozen results are replaced.
"""

import argparse
import csv
from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image
import torch

from calibrate_models import PROJECT_ROOT, file_sha256, load_glaucoma_model
from calibrate_shared_models import load_model
from external_metrics import calculate_metrics, probabilities
from fundus_dataset import get_validation_transform
from investigate_acrima_scale import half_scale, paired_auc_interval

FROZEN = PROJECT_ROOT / "results/external/frozen_run_20261030"
SETTINGS = PROJECT_ROOT / "results/calibration/frozen_settings.json"
PILOT = PROJECT_ROOT / "results/acrima_investigation/scale_pilot_20261202/predictions.csv"
DATASETS = {"ACRIMA": ("acrima_labels.csv", 705), "ORIGA": ("origa_labels.csv", 650)}
MODELS = [(kind, seed) for kind in ("shared", "single") for seed in (42, 43, 44)]


def checkpoint(kind, seed):
    folder = "shared" if kind == "shared" else "glaucoma"
    stem = "shared" if kind == "shared" else "glaucoma"
    return PROJECT_ROOT / f"checkpoints/task11/{folder}/{stem}_seed_{seed}_best.pt"


def build_model(kind, seed):
    """Load a released model and return a function giving glaucoma logits."""
    if kind == "shared":
        model, _ = load_model(seed)
        return lambda batch: model(batch)[1]
    model = load_glaucoma_model(checkpoint(kind, seed), seed)
    return model


def infer(glaucoma_logits, images, changed, label):
    transform = get_validation_transform()
    output = []
    with torch.inference_mode():
        for start in range(0, len(images), 8):
            batch = [transform(Image.fromarray(half_scale(rgb) if changed else rgb))
                     for rgb in images[start:start + 8]]
            values = glaucoma_logits(torch.stack(batch)).reshape(-1)
            if len(values) != len(batch) or not torch.isfinite(values).all():
                raise ValueError("Invalid model output")
            output.extend(values.tolist())
    print(f"  {label} {'half-scale' if changed else 'original'}: {len(output)}", flush=True)
    return np.asarray(output)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = dict(status="running", started_utc=datetime.now(timezone.utc).isoformat(),
                    exploratory=True, models=[f"{k}_seed_{s}" for k, s in MODELS],
                    device="cpu", threads=4, batch_size=8,
                    transformation="256x256 INTER_AREA RGB, centered black 512 canvas",
                    bootstrap=dict(replicates=2000, seed=42, unit="image", paired=True),
                    commit=subprocess.check_output(["git", "rev-parse", "HEAD"],
                                                   cwd=PROJECT_ROOT, text=True).strip(),
                    versions={name: importlib.metadata.version(name) for name in
                              ["torch", "torchvision", "numpy", "pillow", "opencv-python",
                               "scikit-learn"]},
                    hashes={})
    manifest_path = args.output / "manifest.json"
    write_json(manifest_path, manifest)
    try:
        saved_manifest = json.loads((FROZEN / "run_manifest.json").read_text())
        hashes = manifest["hashes"]

        def fingerprint(path):
            value = file_sha256(path)
            hashes[path.relative_to(PROJECT_ROOT).as_posix()] = value
            return value

        if fingerprint(SETTINGS) != saved_manifest["settings_sha256"]:
            raise ValueError("Frozen settings changed")
        settings = json.loads(SETTINGS.read_text())
        fingerprint(FROZEN / "predictions.csv")
        fingerprint(PILOT)
        for name in ["investigate_acrima_scale_seeds.py", "investigate_acrima_scale.py",
                     "fundus_dataset.py", "dual_model.py", "glaucoma_model.py",
                     "resnet_backbone.py", "external_metrics.py", "calibrate_models.py",
                     "calibrate_shared_models.py"]:
            fingerprint(PROJECT_ROOT / "scripts" / name)
        fingerprint(PROJECT_ROOT / "documents/evaluation/acrima_investigation.md")
        for kind, seed in MODELS:
            path = checkpoint(kind, seed)
            key = path.relative_to(PROJECT_ROOT).as_posix()
            if fingerprint(path) != saved_manifest["checkpoint_sha256"][key]:
                raise ValueError(f"Checkpoint changed: {key}")

        saved = {}
        with (FROZEN / "predictions.csv").open(newline="") as handle:
            for r in csv.DictReader(handle):
                if r["disease"] == "glaucoma" and r["dataset"] in DATASETS:
                    saved[(r["model_kind"], int(r["seed"]), r["dataset"], r["path"])] = r
        with PILOT.open(newline="") as handle:
            pilot = {(r["dataset"], r["path"]): float(r["raw_logit"])
                     for r in csv.DictReader(handle) if r["condition"] == "half_scale"}

        data = {}
        for dataset, (filename, expected) in DATASETS.items():
            label_path = PROJECT_ROOT / "labels/external" / filename
            if fingerprint(label_path) != saved_manifest["input_sha256"][label_path.relative_to(PROJECT_ROOT).as_posix()]:
                raise ValueError("Labels changed")
            with label_path.open(newline="") as handle:
                rows = list(csv.DictReader(handle))
            if len(rows) != expected or len({r["path"] for r in rows}) != expected:
                raise ValueError("Missing or duplicate image paths")
            images = []
            for row in rows:
                processed = PROJECT_ROOT / Path("Preprocessed", *Path(row["path"]).parts[1:])
                key = processed.relative_to(PROJECT_ROOT).as_posix()
                if file_sha256(processed) != saved_manifest["input_sha256"][key]:
                    raise ValueError("Processed image changed")
                hashes[key] = saved_manifest["input_sha256"][key]
                with Image.open(processed) as image:
                    rgb = np.asarray(image.convert("RGB"))
                if rgb.shape != (512, 512, 3):
                    raise ValueError("Unexpected processed image size")
                images.append(rgb)
            data[dataset] = (rows, np.array([int(r["glaucoma"]) for r in rows]), images)
        print("Pre-checks passed: settings, checkpoints, labels and images match", flush=True)

        torch.set_num_threads(4)
        results = []
        with (args.output / "predictions.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["model_kind", "seed", "dataset", "path", "label",
                                                        "condition", "raw_logit", "probability", "decision"])
            writer.writeheader()
            for kind, seed in MODELS:
                label = f"{kind}_seed_{seed}"
                print(label, flush=True)
                selected = [r for r in settings["runs"]
                            if (r["model_kind"], r["seed"], r["disease"]) == (kind, seed, "glaucoma")]
                if len(selected) != 1:
                    raise ValueError(f"Expected one setting for {label}")
                s = selected[0]
                metric_settings = dict(scale=s["scale"], offset=s["offset"],
                                       threshold=s["threshold"], margin=s["uncertain_margin"])
                glaucoma_logits = build_model(kind, seed)
                result = dict(model_kind=kind, seed=seed, datasets={})
                for dataset, (rows, labels, images) in data.items():
                    for r in rows:
                        if int(saved[(kind, seed, dataset, r["path"])]["label"]) != int(r["glaucoma"]):
                            raise ValueError("Labels do not match saved predictions")
                    original = infer(glaucoma_logits, images, False, f"{label} {dataset}")
                    error = float(np.max(np.abs(
                        original - [float(saved[(kind, seed, dataset, r["path"])]["raw_logit"]) for r in rows])))
                    if error > 1e-4:
                        raise ValueError(f"Baseline reproduction failed for {label} {dataset}: {error}")
                    changed = infer(glaucoma_logits, images, True, f"{label} {dataset}")
                    entry = dict(baseline_max_logit_difference=error, conditions={})
                    if (kind, seed) == ("shared", 42):
                        pilot_error = float(np.max(np.abs(
                            changed - [pilot[(dataset, r["path"])] for r in rows])))
                        if pilot_error > 1e-4:
                            raise ValueError(f"Pilot reproduction failed for {dataset}: {pilot_error}")
                        entry["pilot_max_logit_difference"] = pilot_error
                    for condition, logits in [("original", original), ("half_scale", changed)]:
                        metrics, _ = calculate_metrics(labels, logits, **metric_settings)
                        entry["conditions"][condition] = metrics[1]
                        probs = probabilities(s["scale"] * logits + s["offset"])
                        for r, logit, p in zip(rows, logits, probs, strict=True):
                            decision = ("Uncertain, refer" if abs(p - s["threshold"]) <= s["uncertain_margin"]
                                        else "Refer" if p >= s["threshold"] else "No concern")
                            writer.writerow(dict(model_kind=kind, seed=seed, dataset=dataset, path=r["path"],
                                                 label=r["glaucoma"], condition=condition,
                                                 raw_logit=float(logit), probability=float(p),
                                                 decision=decision))
                    handle.flush()
                    entry["auroc_difference"] = (entry["conditions"]["half_scale"]["auroc"]
                                                 - entry["conditions"]["original"]["auroc"])
                    entry["auroc_difference_ci95"] = paired_auc_interval(labels, original, changed)
                    result["datasets"][dataset] = entry
                    print(f"  {dataset} AUROC difference {entry['auroc_difference']:+.4f} "
                          f"{entry['auroc_difference_ci95']}", flush=True)
                results.append(result)
                write_json(args.output / "summary.json", results)

        new = [r for r in results if (r["model_kind"], r["seed"]) != ("shared", 42)]
        above_zero = sum(r["datasets"]["ACRIMA"]["auroc_difference_ci95"][0] > 0 for r in new)
        reading = ("consistent across models" if above_zero >= 4
                   else "not replicated" if above_zero <= 1 else "mixed")
        write_json(args.output / "summary.json",
                   dict(models=results, new_models_with_acrima_interval_above_zero=above_zero,
                        new_models=len(new), reading=reading))
        print("New models with ACRIMA interval above zero:", above_zero, "of", len(new), "->", reading)
        manifest.update(status="complete", finished_utc=datetime.now(timezone.utc).isoformat())
    except Exception as exc:
        manifest.update(status="failed", error=str(exc))
        raise
    finally:
        write_json(manifest_path, manifest)


if __name__ == "__main__":
    main()
