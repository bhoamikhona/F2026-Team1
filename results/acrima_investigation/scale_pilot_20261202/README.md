# Exploratory image-scale experiment

Run: 2 December 2026. Shared model, seed 42; glaucoma head only.
This experiment is separate from the frozen external evaluation and does not change the app.

## Method

Each existing processed image was evaluated unchanged and after area-resizing to 256 x 256 and centering it on a black 512 x 512 canvas. Both inputs used the existing RGB normalization. Weights, Platt parameters, disease threshold and uncertainty margin were unchanged. No scale search or threshold fitting was performed.

All 705 ACRIMA and 650 ORIGA images were included. The original logits matched the saved evaluation exactly for both datasets (maximum absolute difference 0). File hashes matched the recorded inputs. The plan is in `documents/evaluation/acrima_investigation.md`.

## Results

Sensitivity, specificity and referral rate below use final referral, including uncertain cases.

| Dataset | Input | AUROC | Sensitivity | Specificity | Referred | Uncertain | Brier |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ACRIMA | original | 0.5098 | 14.65% | 83.17% | 15.60% | 6.38% | 0.5540 |
| ACRIMA | half_scale | 0.6575 | 42.68% | 82.52% | 31.63% | 3.69% | 0.5269 |
| ORIGA | original | 0.7665 | 69.64% | 68.46% | 41.38% | 4.31% | 0.2276 |
| ORIGA | half_scale | 0.7755 | 99.40% | 10.79% | 91.85% | 6.46% | 0.2260 |

Paired AUROC differences (half-scale minus original), with 95% percentile intervals from 2,000 image-level bootstrap resamples using seed 42:

- ACRIMA: +0.1477, interval [+0.1002, +0.1936].
- ORIGA: +0.0090, interval [-0.0202, +0.0388].

## Interpretation

ACRIMA ranking improved in this fixed experiment. Glaucoma referrals increased from 58 to 169 of 396, while false referrals increased from 52 to 54 of 309. However, 227 glaucoma cases were still not referred, so this is not a satisfactory screening result.

ORIGA showed little evidence of a ranking improvement: its paired interval includes zero. With the frozen decision rule, false referrals increased from 152 to 430 of 482 and total referrals increased from 269 to 597 of 650. A nearly unchanged AUROC therefore does not imply an acceptable operating point.

The intervention demonstrates sensitivity to this combined scale-and-padding transformation. It does not identify the cause of the original ACRIMA failure. It is not recommended as a drop-in production change, and no approved settings or results were replaced.

## Limitations and next steps

- Single model seed and only two datasets; replication is needed before generalizing.
- External results had already been inspected. This is exploratory, not a new untouched test.
- Padding also changes borders, context and effective resolution. It cannot restore retinal context absent from ACRIMA, so this does not isolate optic-disc size.
- Image-level bootstrap cannot account for unavailable patient identifiers or fellow-eye dependence. Intervals do not include model-training variability.
- The original source definition of the ACRIMA filename label convention remains unconfirmed. Labels were not changed.
- Any future deployment candidate would need calibration on development data under its own preprocessing, followed by independent evaluation. These external results must not be used to tune a new clinical cutoff.
- The appropriate conclusion for this pilot is to retain the approved pipeline and document the result. A future research extension could replicate across seeds and reserve untouched data for confirmation.

## Files and reproduction

- `predictions.csv`: 2,710 image-condition rows, preserving path, label, raw logit, calibrated probability and decision.
- `summary.json`: full metrics and paired AUROC intervals.
- `manifest.json`: run status, source hashes, environment, model checkpoint and fixed parameters.
- Script: `scripts/investigate_acrima_scale.py`.
- Tests: `tests/test_acrima_scale.py`; 21 tests passed together with `tests/test_external_metrics.py`.

From the repository root, use a fresh output directory:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/investigate_acrima_scale.py --output results/acrima_investigation/new_scale_run
```
