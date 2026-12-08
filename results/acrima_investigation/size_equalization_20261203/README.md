# Exploratory size-equalization test

Run: 3 December 2026 (local time; 4 December 02:37 to 02:42 UTC in
`manifest.json`). Shared model, seed 42; glaucoma head only.
This test is separate from the frozen external evaluation and does not change the app.

## Method

The plan was committed and pushed before the run (commit 28a5cc1, section
"Fixed size-equalization test plan" in `documents/evaluation/acrima_investigation.md`).

All 705 ACRIMA images were scored in two conditions:

- Current: the stored processed images used in the frozen run.
- Size-equalized: each original image passed through the existing `crop_fundus`
  function, was resized to 265 x 265 with `cv2.INTER_AREA`, then to 512 x 512 with
  `cv2.INTER_AREA`, then JPEG-encoded with OpenCV defaults and decoded, all in memory.

Weights, normalization, Platt parameters, threshold and uncertainty margin were
unchanged. Only one size was tried. No image files were written.

Checks before scoring, all passed:

- Frozen settings, labels, saved predictions and all 705 processed images matched
  the hashes recorded in the frozen run manifest.
- The in-memory preprocessing without the 265 px step reproduced all 705 stored
  processed images byte for byte.
- The current condition reproduced the saved logits exactly (maximum absolute
  difference 0).

## Results

Sensitivity, specificity and referral rate use final referral, including uncertain cases.

| Input | AUROC | Sensitivity | Specificity | Referred | Uncertain | Brier (calibrated) |
| --- | --- | --- | --- | --- | --- | --- |
| current | 0.5098 | 14.65% | 83.17% | 15.60% | 6.38% | 0.5540 |
| size_equalized | 0.4985 | 16.41% | 79.29% | 18.30% | 8.94% | 0.5533 |

Paired AUROC difference (size-equalized minus current), 95% percentile interval from
2,000 image-level bootstrap resamples with seed 42: -0.0113, interval [-0.0182, -0.0047].

Within-label Spearman correlation between original image width and logit:

| Input | Normal | Glaucoma |
| --- | --- | --- |
| current | -0.379 | -0.216 |
| size_equalized | -0.371 | -0.182 |

## Interpretation

Reducing every original to the same pixel size before preprocessing did not improve
ACRIMA ranking; AUROC decreased slightly. Under the rule fixed in the plan, this result
gives no support for differences in original pixel size as a contributor to the poor
ACRIMA ranking. It does not rule out resolution-related effects: resizing to one size
does not make sharpness exactly equal across images.

After equalization, wider originals still received lower scores within each label
group, with correlations close to those of the current inputs. A possible explanation
is that the relation reflects image content, such as how much of the retina each crop
shows or the apparent scale of the optic disc. This was not tested here.

## Limitations

- Single model and seed; exploratory, informed by already-seen ACRIMA results.
- Resizing to 265 px also adds blur and changes compression for most images, and
  enlarges the 25 glaucoma images narrower than 265 px. It does not change framing.
- The result does not rule out other explanations. Image framing and labeling criteria
  remain unresolved.
- Image-level bootstrap cannot account for unavailable patient identifiers. Intervals do
  not include model-training variability.

## Files and reproduction

- `predictions.csv`: 1,410 image-condition rows with path, label, original width, raw
  logit, calibrated probability and decision.
- `summary.json`: full metrics, within-label correlations and the paired AUROC interval.
- `manifest.json`: run status, source hashes (including the script, SHA-256
  0847ff0c...), environment, model checkpoint and fixed parameters. The recorded commit
  is the plan commit; the script was committed after the run, with the same file hash.
- Script: `scripts/investigate_acrima_size.py`.
- Tests: `tests/test_acrima_size.py`; 8 tests passed together with
  `tests/test_acrima_scale.py`.

From the repository root, use a fresh output directory:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/investigate_acrima_size.py --output results/acrima_investigation/new_size_run
```
