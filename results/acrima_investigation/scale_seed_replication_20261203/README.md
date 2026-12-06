# Exploratory half-scale replication across six glaucoma models

Run: 3 December 2026 (local time; 4 December 03:30 to 04:19 UTC in `manifest.json`).
All six released glaucoma models: shared and single-task, seeds 42, 43 and 44.
This replication is separate from the frozen external evaluation and does not change the app.

## Method

The plan was committed and pushed before the run (commit 4ff30fb, section
"Fixed seed replication plan for the half-scale experiment" in
`documents/evaluation/acrima_investigation.md`).

The transformation is the same as in `scale_pilot_20261202`: each processed image was
scored unchanged and after resizing to 256 x 256 with `cv2.INTER_AREA`, centered on a
black 512 x 512 canvas. All 705 ACRIMA and 650 ORIGA images were used. Each model used
its own frozen Platt parameters, threshold and uncertainty margin. Nothing was fitted
or tuned.

Checks, all passed:

- Frozen settings, all six checkpoints, labels and all processed images matched the
  hashes recorded in the frozen run manifest.
- For every model and dataset, unchanged-image logits reproduced the saved frozen
  logits exactly (maximum absolute difference 0).
- For shared seed 42, half-scale logits reproduced the pilot exactly (maximum absolute
  difference 0). This model is a reproduction check and is not counted as new evidence.

## Results

AUROC change is half-scale minus original, with a 95% percentile interval from 2,000
paired image-level bootstrap resamples (seed 42). Sensitivity, specificity and referral
rate use final referral under each model's frozen settings, shown as original / half-scale.

| Model | Dataset | AUROC original | AUROC half-scale | Change [95% interval] | Sensitivity | Specificity | Referred |
| --- | --- | --- | --- | --- | --- | --- | --- |
| shared 42 | ACRIMA | 0.5098 | 0.6575 | +0.1477 [+0.1002, +0.1936] | 14.65% / 42.68% | 83.17% / 82.52% | 15.60% / 31.63% |
| shared 42 | ORIGA | 0.7665 | 0.7755 | +0.0090 [-0.0202, +0.0388] | 69.64% / 99.40% | 68.46% / 10.79% | 41.38% / 91.85% |
| shared 43 | ACRIMA | 0.6418 | 0.6572 | +0.0154 [-0.0386, +0.0670] | 3.03% / 29.29% | 97.41% / 84.14% | 2.84% / 23.40% |
| shared 43 | ORIGA | 0.7419 | 0.7430 | +0.0011 [-0.0307, +0.0352] | 80.95% / 69.64% | 56.85% / 62.24% | 52.92% / 46.00% |
| shared 44 | ACRIMA | 0.5136 | 0.6139 | +0.1003 [+0.0660, +0.1335] | 22.98% / 9.09% | 84.47% / 99.68% | 19.72% / 5.25% |
| shared 44 | ORIGA | 0.7377 | 0.7600 | +0.0223 [-0.0183, +0.0658] | 51.19% / 47.62% | 83.20% / 86.93% | 25.69% / 22.00% |
| single 42 | ACRIMA | 0.3144 | 0.6141 | +0.2997 [+0.2573, +0.3415] | 84.60% / 10.10% | 5.83% / 98.38% | 88.79% / 6.38% |
| single 42 | ORIGA | 0.7795 | 0.7204 | -0.0592 [-0.1016, -0.0161] | 61.31% / 44.05% | 77.80% / 84.02% | 32.31% / 23.23% |
| single 43 | ACRIMA | 0.5048 | 0.6794 | +0.1746 [+0.1313, +0.2144] | 12.88% / 37.63% | 94.17% / 89.97% | 9.79% / 25.53% |
| single 43 | ORIGA | 0.7759 | 0.7526 | -0.0234 [-0.0596, +0.0146] | 69.64% / 93.45% | 69.71% / 27.18% | 40.46% / 78.15% |
| single 44 | ACRIMA | 0.4042 | 0.6143 | +0.2101 [+0.1571, +0.2636] | 9.85% / 29.80% | 77.67% / 83.17% | 15.32% / 24.11% |
| single 44 | ORIGA | 0.7506 | 0.7758 | +0.0253 [-0.0057, +0.0591] | 53.57% / 97.62% | 79.25% / 14.32% | 29.23% / 88.77% |

Reading rule from the plan, applied to the five models other than shared seed 42: four
of five had an ACRIMA AUROC increase with an interval above zero, so the improvement is
described as consistent across models.

## Interpretation

ACRIMA AUROC increased numerically for all six models, with intervals above zero for
five of six (four of the five newly tested models). Shared seed 43, which had the
highest original ACRIMA AUROC, had a small increase whose interval includes zero. This
supports sensitivity to image presentation as a contributor to the ACRIMA performance
drop. Scale, padding and resolution effects remain combined, so the experiment does not
isolate a single cause.

On ORIGA, AUROC changes were small for five models (intervals include zero). Single-task
seed 42 decreased (-0.0592, interval below zero).

Decision performance under the frozen thresholds changed differently across models.
ORIGA referrals rose sharply for shared 42, single 43 and single 44, and fell for the
other three. ACRIMA sensitivity rose for four models and fell for shared 44 (22.98% to
9.09%) and single 42 (84.60% to 10.10%). The frozen thresholds were set for the current
inputs, so the transformation is unsuitable as a direct deployment change.

## Limitations

- Exploratory replication on the same datasets, informed by already-seen ACRIMA
  results. It is not independent confirmation on new data.
- The six models share training data and pipeline; seeds capture training variability,
  not dataset variability.
- Image-level bootstrap cannot account for unavailable patient identifiers. Intervals do
  not include model-training variability.
- Labeling criteria remain untested.

## Files and reproduction

- `predictions.csv`: 16,260 rows (6 models x 1,355 images x 2 conditions) with model,
  seed, dataset, path, label, condition, raw logit, calibrated probability and decision.
- `summary.json`: full metrics per model and dataset, paired AUROC intervals and the
  reading-rule outcome.
- `manifest.json`: run status, source and checkpoint hashes (script SHA-256
  1f614c72...), environment and fixed parameters. The recorded commit is the plan
  commit; the script was committed after the run, with the same file hash.
- Script: `scripts/investigate_acrima_scale_seeds.py`.
- Tests: `tests/test_acrima_scale_seeds.py`; 11 tests passed together with
  `tests/test_acrima_scale.py` and `tests/test_acrima_size.py`.

From the repository root, use a fresh output directory (about 50 minutes on CPU):

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/investigate_acrima_scale_seeds.py --output results/acrima_investigation/new_seed_run
```
