"""Read-only local validation of EyeQ's integrated ONNX model against frozen scores."""
import csv
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
os.environ.setdefault('ORT_THREADS', '1')

import cv2
from backend.onnx_model import get_runtime
from backend.onnx_calibration import (
    CONDITIONS, load_frozen_settings, calibrate_logit, classify_probability,
    requires_referral,
)
from scripts.preprocess_images import preprocess_image

baseline = ROOT / 'results/calibration/shared/shared_seed_42_validation.csv'
raw_dir = ROOT / 'data/Internal/ODIR-5K/Training Images'
with baseline.open(newline='', encoding='utf-8-sig') as handle:
    rows = list(csv.DictReader(handle))
if len(rows) != 1024 or len({r['filename'] for r in rows}) != 1024:
    raise SystemExit('Expected exactly 1,024 unique validation filenames.')
missing = [r['filename'] for r in rows if not (raw_dir / r['filename']).is_file()]
print(f'Validation images found: {len(rows)-len(missing)}/{len(rows)}', flush=True)
if missing:
    raise SystemExit(f'Missing validation photos (first 10): {missing[:10]}')
_, settings = load_frozen_settings()
raw_bytes = baseline.read_bytes()
hashes = {hashlib.sha256(b).hexdigest() for b in (raw_bytes, raw_bytes.replace(b'\r\n', b'\n'), raw_bytes.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))}
for condition in CONDITIONS:
    if settings[condition]['prediction_sha256'] not in hashes:
        raise SystemExit(f'Frozen prediction CSV hash mismatch for {condition}.')
print('Frozen prediction CSV hash verified.', flush=True)
meta = baseline.with_suffix('.meta.json')
source_hashes = json.loads(meta.read_text(encoding='utf-8'))['input_source_sha256'] if meta.is_file() else {}
verified, changed, unavailable = 0, 0, 0
runtime = get_runtime()
stats = {c: dict(max_logit_error=0.0, max_probability_error=0.0, classification_changes=0, referral_changes=0, positive_classification_changes=0, positive_referral_changes=0) for c in CONDITIONS}
changes = []
with tempfile.TemporaryDirectory(prefix='eyeq-validation-') as folder:
    for index, row in enumerate(rows, 1):
        name = row['filename']
        processed = Path(folder) / name
        if not preprocess_image(raw_dir / name, processed):
            raise RuntimeError(f'Preprocessing failed: {name}')
        expected = source_hashes.get(f'Preprocessed/ODIR/{name}')
        if expected is None:
            unavailable += 1
        elif hashlib.sha256(processed.read_bytes()).hexdigest() == expected:
            verified += 1
        else:
            changed += 1
        image = cv2.imread(str(processed))
        if image is None:
            raise RuntimeError(f'Cannot read preprocessed image: {name}')
        predictions, _ = runtime.screen(image)
        for condition in CONDITIONS:
            old_logit = float(row[f'{condition}_logit'])
            old_prob = calibrate_logit(old_logit, settings[condition])
            old_result = classify_probability(old_prob, settings[condition])
            new = predictions[condition]
            s = stats[condition]
            s['max_logit_error'] = max(s['max_logit_error'], abs(old_logit-new['raw_score']))
            s['max_probability_error'] = max(s['max_probability_error'], abs(old_prob-new['calibrated_score']))
            classification_changed = old_result != new['result']
            referral_changed = requires_referral(old_result) != requires_referral(new['result'])
            positive = int(row[condition]) == 1
            s['classification_changes'] += int(classification_changed)
            s['referral_changes'] += int(referral_changed)
            s['positive_classification_changes'] += int(positive and classification_changed)
            s['positive_referral_changes'] += int(positive and referral_changed)
            if classification_changed:
                changes.append(dict(filename=name, condition=condition, label=int(row[condition]), frozen_probability=old_prob, onnx_probability=new['calibrated_score'], frozen_result=old_result, onnx_result=new['result']))
        if index % 50 == 0 or index == len(rows):
            print(f'Validated {index}/{len(rows)}', flush=True)
        processed.unlink()
report = dict(images=len(rows), preprocessed_hashes=dict(matched=verified, different=changed, unavailable=unavailable), conditions=stats, classification_changes=changes)
output = ROOT.parent / 'eyeq-onnx-validation-report.json'
output.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print('\nVALIDATION SUMMARY')
print(json.dumps({k:v for k,v in report.items() if k != 'classification_changes'}, indent=2))
print(f'Report: {output}')
if changed or unavailable:
    print('NOTE: Some regenerated image hashes were not verified. Numerical differences cannot be attributed solely to ONNX.')
if changes:
    print('NOTE: Classification differences require review before production approval.')
