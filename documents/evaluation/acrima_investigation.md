# ACRIMA performance investigation

## Purpose

Investigate the low glaucoma performance on ACRIMA.
The approved model and frozen settings remain unchanged.

## Summary

Written on 3 December 2026 and updated on 4 December 2026 after the seed
replication. Details and evidence are in the sections below.

The approved model (shared, seed 42) could not distinguish glaucoma from
non-glaucoma images on ACRIMA: AUROC 0.5098, sensitivity 14.65% and
specificity 83.17% under the frozen settings.

What was checked:

- Labels follow the authors' filename convention, confirmed from the dataset
  Readme. Counts match the paper (396 glaucoma, 309 normal).
- The saved metrics were reproduced from the saved predictions, and the
  preprocessing reproduces the evaluated images byte for byte. This shows the
  pipeline is consistent, not that its preprocessing suits ACRIMA.
- The low AUROC does not depend on the threshold or calibration, because both
  keep the order of the scores. Glaucoma and non-glaucoma images received
  almost the same score distribution.
- ACRIMA images are close-up crops around the optic disc, while the model was
  trained on wider retinal photographs.
- Making the image content smaller (half-scale on a black canvas) raised
  ACRIMA AUROC to 0.6575, a paired change of +0.1477 (95% interval +0.1002
  to +0.1936). On ORIGA, the same change raised referrals from 41.38% to
  91.85% under the frozen settings, so it is not usable as a drop-in fix.
- Repeated on all six released glaucoma models (shared and single-task,
  seeds 42 to 44), the same change raised ACRIMA AUROC for all six, with
  95% intervals above zero for five. Shared seed 43 (+0.0154) had an
  interval that includes zero. On ORIGA, single-task seed 42 AUROC fell
  (-0.0592), and referral and sensitivity under the frozen thresholds
  changed differently across models, sometimes for the worse.
- Glaucoma originals are larger than non-glaucoma originals (median width 673
  against 346 px), and larger originals received lower scores. The tested
  size adjustment (all originals reduced to 265 px first) did not improve
  AUROC (0.4985), while the half-scale change removed the relation between
  width and score.

Conclusion: the models struggled with ACRIMA's close-up retinal photos.
Reducing image scale and adding black padding improved ACRIMA AUROC across
all six models, with confidence intervals above zero for five. This supports
sensitivity to image presentation as a contributor to the performance drop.
However, scale, padding and resolution effects remain combined, so the
experiment does not isolate a single cause. Referral performance under the
frozen thresholds sometimes deteriorated, making the transformation
unsuitable as a direct deployment change, so the app was kept unchanged.
Differences in labeling criteria between datasets could not be tested:
ACRIMA releases only images and labels, without the clinical information
(such as eye pressure, visual field or OCT results) behind each diagnosis,
and the team has no clinicians to re-grade the images under one shared rule.

All experiments after the baseline check were exploratory and were informed
by already-seen ACRIMA results. The replication used the same datasets, so it
is not independent confirmation. Any claim of improvement would need
evaluation on untouched data.

## Saved baseline

Source: `results/external/frozen_run_20261030/metrics.csv`

Model: shared model, seed 42.
Decision policy: `final_referral`, including "Uncertain, refer".

- Images: 705
- Glaucoma: 396
- Non-glaucoma: 309
- AUROC: 0.5098
- AUROC 95% confidence interval: 0.4666–0.5540
- Sensitivity: 14.65%
- Specificity: 83.17%
- Referral rate: 15.60%
- Glaucoma cases referred: 58 of 396
- Glaucoma cases not referred: 338 of 396

These are the previously saved results, not a new evaluation run.

## Local label and path check

Checked on 27 November 2026 without regenerating labels or running the model.

- All 705 rows in `labels/external/acrima_labels.csv` have unique paths.
- Every path points to an existing original image, and its filename matches the CSV.
- Every saved label matches the current script's rule: filenames containing
  `_g_` receive label 1; other filenames receive label 0.
- Images Im001 through Im309 have label 0 (309 images). Images Im310 through
  Im705 have label 1 (396 images).
- Every row has `split=test`.

No accompanying label file or README was found under `data/External/ACRIMA`.
No archive with ACRIMA in its filename was found under repository `data/`
or directly in the local Downloads folder.

These checks establish that the CSV agrees with the local filenames and that
the original image paths resolve. They do not independently confirm the
authors' meaning of `_g_`. Source confirmation remains open; this is not
evidence that the labels are wrong. No labels were changed. (Source
confirmation was completed on 3 December 2026; see "Dataset source".)

## Preprocessing and saved-run check

Checked on 27 November 2026 using the local Python environment (OpenCV 4.14.0).

- All 705 processed images resolve under `Preprocessed/ACRIMA/Images/`
  using the same path mapping as `scripts/evaluate_external.py`.
- All 705 decode as 512 x 512, three-channel images.
- The SHA-256 hash of every processed image matches its recorded hash in
  `results/external/frozen_run_20261030/run_manifest.json`.
- The ACRIMA label CSV also matches its recorded SHA-256 hash.
- For every original image, the existing `crop_fundus` function from
  `scripts/preprocess_images.py` was applied, followed by a 512 x 512 resize
  with `cv2.INTER_AREA` and default JPEG encoding. All 705 recreated files
  matched the existing processed files byte for byte. Recreation was done
  in memory; no image files were overwritten.

This confirms that the current local inputs match the recorded evaluation
inputs and that the current preprocessing reproduces them. It does not prove
that this crop is the best choice for ACRIMA or preserves every clinically
relevant feature. Assessing that is part of the performance investigation.
No model inference was rerun, and no frozen settings were changed.

## Baseline recalculated from saved predictions

Checked on 27 November 2026. No model was run; only saved outputs were read.

Input: `results/external/frozen_run_20261030/predictions.csv`, filtered to
`dataset=ACRIMA`, `model_kind=shared`, `seed=42` and `disease=glaucoma`.

- The filter returns 705 rows with 705 unique paths.
- The `label` column in these rows matches `labels/external/acrima_labels.csv`
  for every path (0 mismatches): 396 positives and 309 negatives.

Method:

- AUROC was computed directly as the Mann-Whitney statistic: over all
  396 x 309 glaucoma and non-glaucoma pairs, the share of pairs in which the
  glaucoma image has the higher score, counting ties as one half.
- AUROC was computed twice, from the `probability` column (calibrated) and
  from the `raw_logit` column. Both give 0.5098. This is expected: Platt
  scaling with a positive slope keeps the order of the scores, so it cannot
  change AUROC.
- An image counts as referred when its `decision` is `Refer` or
  `Uncertain, refer`, which is the `final_referral` policy. Sensitivity is
  TP / 396, specificity is TN / 309 and the referral rate is
  (TP + FP) / 705.

| Metric | Recalculated | Saved in `metrics.csv` |
|---|---|---|
| AUROC | 0.5098 | 0.5098 |
| True positives (referred glaucoma) | 58 | 58 |
| False positives (referred non-glaucoma) | 52 | 52 |
| True negatives | 257 | 257 |
| False negatives (missed glaucoma) | 338 | 338 |
| Sensitivity | 14.65% | 14.65% |
| Specificity | 83.17% | 83.17% |
| Referral rate | 15.60% | 15.60% |

Decision counts: 65 `Refer`, 45 `Uncertain, refer` and 595 `No concern`.
The frozen glaucoma threshold for this model is about 0.0147 and the
uncertainty margin is about 0.0012.

All recalculated values match the saved metrics. The bootstrap confidence
interval was not recalculated. This check confirms the arithmetic of the saved
results. It does not explain why performance on ACRIMA is low.

## Dataset source

ACRIMA was released with: A. Diaz-Pinto, S. Morales, V. Naranjo, T. Köhler,
J. M. Mossi and A. Navea, "CNNs for automatic glaucoma assessment using fundus
images: an extensive validation," *BioMedical Engineering OnLine*, vol. 18,
art. 29, 2019. DOI: 10.1186/s12938-019-0649-y. Open-access copy:
https://pmc.ncbi.nlm.nih.gov/articles/PMC6425593/ (ref12 in the technical paper).

What the paper states:

- The database has 705 fundus images: 396 glaucomatous and 309 normal.
- All images were annotated by two glaucoma experts.
- The released images are cropped around the optic disc.
- The data are linked from https://figshare.com/s/c2d31f850af14c5b5232.
- The authors note that public glaucoma datasets use different labeling
  criteria, for example whether experts used the patient's clinical history
  or only the image.
- With their own model and preprocessing, testing on ACRIMA only gave an AUC
  of 0.7678. This is context, not a directly comparable result.

Comparison with the local files:

- **Verified:** the local counts match the paper. The 396 filenames containing
  `_g_` (Im310 to Im705) match the 396 glaucomatous images, and the 309 other
  filenames (Im001 to Im309) match the 309 normal images.
- **Not confirmed:** the paper does not describe the `_g_` filename convention
  or provide a per-image label list. Matching totals are consistent with the
  convention but do not show that each image has the authors' label. The
  figshare page could not be read during this check.

Update, 3 December 2026: the filename convention is confirmed by the
authors' dataset documentation. The figshare item above contains
`Database.zip` (22.51 MB), which holds an `Images` folder and a `Readme.txt`.
That Readme states:

- The database has 705 fundus images, 396 glaucomatous and 309 normal,
  collected at FISABIO Oftalmología Médica in Valencia, Spain.
- Images were annotated by glaucoma experts, cropped around the optic disc
  and renamed.
- Image names are "Im", a three-digit number from 001 to 705, then the label
  ("_g_" for a pathological image, "_" for a normal image), then "ACRIMA".
  Its examples are "Im686_g_ACRIMA" (glaucomatous) and "Im001_ACRIMA"
  (normal).

This matches the rule in `scripts/build_external_labels.py`, so the
project-generated labels follow the authors' convention. It confirms the
naming rule, not each diagnosis. The Readme does not describe how the crop
size was chosen or why original image sizes differ between the two groups.
The Readme was read from the archive on figshare; the archive was not added
to the repository.

## Checks still needed

- None for the label convention (resolved on 3 December 2026; see the update
  under "Dataset source").

## Score distribution check

Checked on 27 November 2026. No model was run; only saved outputs were read.

Input: `results/external/frozen_run_20261030/predictions.csv`, glaucoma rows
only. Scores are the `raw_logit` column (higher means more likely glaucoma).
Quantiles are the 10th, 25th, 50th (median), 75th and 90th percentiles of
each label group. "At or above threshold" uses the calibrated `probability`
and the frozen threshold, before uncertain referrals.

Shared model, seed 42 (frozen threshold about 0.0147 for every dataset):

| Dataset | Group | n | Logit quantiles (10/25/50/75/90%) | At or above threshold |
|---|---|---|---|---|
| ORIGA | Glaucoma | 168 | -3.50, -1.56, 0.23, 2.31, 4.77 | 67.9% |
| ORIGA | No glaucoma | 482 | -6.56, -4.97, -2.73, -0.73, 1.21 | 29.3% |
| DRISHTI-GS | Glaucoma | 70 | -3.17, -0.81, 1.58, 4.99, 6.27 | 77.1% |
| DRISHTI-GS | No glaucoma | 31 | -7.83, -6.43, -3.26, -1.46, 0.15 | 25.8% |
| retina_dataset_2016 | Glaucoma | 101 | -2.79, -1.36, 0.57, 2.59, 4.92 | 69.3% |
| retina_dataset_2016 | No glaucoma | 500 | -4.30, -3.10, -1.77, -0.68, 0.55 | 34.4% |
| ACRIMA | Glaucoma | 396 | -8.79, -5.93, -3.24, -1.83, -1.06 | 10.6% |
| ACRIMA | No glaucoma | 309 | -7.95, -5.90, -3.57, -1.86, -0.88 | 13.3% |

ACRIMA AUROC for every model and seed, computed from `raw_logit` with the
same pairwise method as above:

| Model | Seed 42 | Seed 43 | Seed 44 | Mean |
|---|---|---|---|---|
| Shared | 0.510 | 0.642 | 0.514 | 0.555 |
| Single-task glaucoma | 0.314 | 0.505 | 0.404 | 0.408 |

The means match the values reported in the technical paper (0.555 and 0.408).

Findings from the saved scores:

- On ORIGA, DRISHTI-GS and retina_dataset_2016, glaucoma images have clearly
  higher scores than non-glaucoma images (median logits above zero against
  medians of -1.77 to -3.26).
- On ACRIMA, the two groups have almost the same score distribution (medians
  -3.24 and -3.57, and similar spread). Both groups score in the range of the
  non-glaucoma images from the other datasets.
- Because the two ACRIMA distributions overlap almost completely, moving the
  threshold changes the referral rate of both groups by similar amounts. A
  different threshold or a different calibration would therefore not be
  expected to fix the low ACRIMA performance for this model.
- ACRIMA AUROC varies widely across seeds (0.314 to 0.642).
- The single-task model with seed 42 has an AUROC of 0.314, well below 0.5:
  it gives glaucoma images slightly lower scores than non-glaucoma images.
  A confidence interval for this value was not computed here.

What these findings do not show: they describe how the model scored ACRIMA.
They do not identify the cause.

## Hypotheses not yet tested

Each of these is consistent with the scores above, and none has been tested:

- **Image framing.** ACRIMA images are released already cropped around the
  optic disc, while the models were trained on full fundus photographs from
  ODIR-5K. After preprocessing, the optic disc may appear at a very different
  scale from what the models saw in training.
- **Labeling criteria.** The ACRIMA authors note that public datasets use
  different labeling criteria. ACRIMA's definition of glaucoma may differ from
  the ODIR-5K labels used for training.
- **Acquisition differences.** Camera, image quality or other capture
  differences may affect the scores.

The below-chance result of one model suggests that some image property
differs between the two ACRIMA groups and pushes scores in the wrong
direction. What that property is remains unknown.

Next planned check: compare a sample of preprocessed ACRIMA images with
preprocessed images from another external dataset (for example ORIGA) to see
what the model receives as input, in particular the size of the optic disc.

Status note added on 3 December 2026: image framing was later examined in
"Initial visual framing check" and "Pilot outcome", and acquisition
differences in "Original image property check". Labeling criteria remain
untested. None of the three is established as the cause.

## Initial visual framing check

Checked on 2 December 2026. Selected four images per dataset and label group
from ORIGA and ACRIMA (16 images total). Within each group, shared seed 42
glaucoma prediction rows were sorted by path, then sampled using a fresh
`random.Random(42).sample(group, 4)`. Selection did not use prediction scores.
The existing processed images were viewed at the same display size.

| Dataset | Label | Selected filenames |
| --- | --- | --- |
| ORIGA | 0 | 408.jpg, 062.jpg, 013.jpg, 475.jpg |
| ORIGA | 1 | 645.jpg, 229.jpg, 076.jpg, 382.jpg |
| ACRIMA | 0 | Im058_ACRIMA.jpg, Im013_ACRIMA.jpg, Im141_ACRIMA.jpg, Im126_ACRIMA.jpg |
| ACRIMA | 1 | Im637_g_ACRIMA.jpg, Im367_g_ACRIMA.jpg, Im322_g_ACRIMA.jpg, Im689_g_ACRIMA.jpg |

In this sample, ORIGA retains a broad fundus view, while ACRIMA shows a much
tighter view around the optic disc. The disc occupies a visibly larger fraction
of the ACRIMA inputs despite both datasets having 512 x 512 processed images.
This supports investigating image framing as a candidate explanation. It is
not a measured disc-size comparison across the full datasets, does not verify
diagnoses, and does not establish that framing caused the performance drop.
An additional ODIR training sample was checked on 2 December: rows with
`split=train` were grouped by glaucoma label and sorted by filename, then four
were selected per group using a fresh `random.Random(42)` for each group.
Label 0: 2219_right.jpg, 1186_right.jpg, 3145_right.jpg, 2991_right.jpg.
Label 1: 1495_left.jpg, 1238_right.jpg, 1212_right.jpg, 2030_right.jpg.
These processed training examples also retain a broad retinal view, although
clarity and illumination vary and the disc is not clearly visible in every
example. This small sample supports the framing hypothesis, not a causal claim.

Before testing an intervention, compare a fixed sample of training inputs and
define the transformation and evaluation measures in advance. A scale/padding
experiment could test sensitivity to framing, but cannot restore the retinal
context absent from the original ACRIMA images. Any experiment informed by
these external results must be reported as exploratory, without changing the
approved model or retrospectively replacing the frozen external evaluation.

## Fixed exploratory experiment plan

Recorded before running the intervention on 2 December 2026.

- Question: does reducing the apparent image scale improve glaucoma ranking
  on ACRIMA for the deployed shared seed-42 model?
- Compare original processed RGB images with images resized to 256 x 256
  using area interpolation, centered on a black 512 x 512 RGB canvas.
  No extra JPEG encoding is applied to either branch of this experiment.
- Use all 705 ACRIMA images and all 650 ORIGA images as a comparison dataset.
  ORIGA helps reveal whether the change damages performance elsewhere.
- Keep weights, normalization, calibration, thresholds and margins fixed.
  Do not search over scales or select new cutoffs using these results.
- Recompute unchanged-image scores and compare them with saved logits before
  running the intervention. Stop if the maximum absolute difference exceeds
  0.0001 or input fingerprints differ from the frozen run.
- Primary measure: paired change in AUROC. Also report sensitivity,
  specificity, referral rate, uncertain rate and calibrated Brier score.
  Use 2,000 paired image-level bootstrap resamples (seed 42) for the AUROC
  difference interval. Patient dependence cannot be accounted for here.
- This is a single-model exploratory experiment informed by already-seen
  external results. An improved score would not confirm the cause or justify
  deployment. Padding also changes borders, context and effective resolution;
  it does not isolate optic-disc scale or reconstruct missing retinal context.
- Save code, per-image predictions, input hashes and metrics separately.
  Report an unsuccessful intervention as such; do not replace frozen results.

Clarification added on 2 December 2026, after the plan was recorded: "the
deployed shared seed-42 model" refers to the approved shared seed-42 PyTorch
checkpoint, which is the model this experiment used. The application runs an
ONNX conversion of that checkpoint. The team reported close agreement on the
1,024 validation eyes, with one cataract classification difference associated
with preprocessing. That comparison is separate from this investigation. The
plan above is otherwise unchanged.

## Pilot outcome

The fixed experiment completed on 2 December 2026. Full evidence and
reproduction instructions are in
`results/acrima_investigation/scale_pilot_20261202/README.md`.

- Both unchanged-image runs reproduced the saved logits exactly.
- ACRIMA AUROC increased from 0.5098 to 0.6575. The paired difference was
  +0.1477 (image-bootstrap 95% interval +0.1002 to +0.1936).
- ACRIMA sensitivity increased from 14.65% to 42.68%, but 227 of 396 glaucoma
  cases were still not referred. Specificity changed from 83.17% to 82.52%.
- ORIGA AUROC changed from 0.7665 to 0.7755; its difference interval includes
  zero. Its referral rate increased from 41.38% to 91.85%, and specificity
  dropped from 68.46% to 10.79% using the unchanged decision rule.

Conclusion: the combined scale-and-padding intervention affects the model's
outputs and improves ACRIMA ranking in this pilot, but is unsuitable as a
drop-in change to the approved pipeline. Retain the frozen production setup.
This is exploratory evidence from one seed, not proof of causation or a
validated improvement. No threshold was tuned on these external results.

## Original image property check

Checked on 3 December 2026. No model was run. This check looks at the
"acquisition differences" hypothesis: whether the two ACRIMA label groups
differ in simple image properties. Some of these properties (for example
colour, contrast and sharpness) could also relate to the disease itself.

Method: `scripts/acrima_image_properties.py` reads all 705 original ACRIMA
images (before preprocessing), the project-generated labels in
`labels/external/acrima_labels.csv` (built from the `_g_` filename rule; the
rule was confirmed from the authors' dataset Readme later on 3 December 2026,
see "Dataset source"), and the saved seed 42 glaucoma logits in
`results/external/frozen_run_20261030/predictions.csv`. For each property it
reports the median per label group, the AUC of the property alone for
separating the groups (0.5 means no separation; values far below 0.5 mean
separation in the other direction), and the Spearman correlation with the
saved logits. Output: `results/acrima_investigation/image_properties_20261203/`
(`image_properties.csv` per image, `summary.json`).

| Property | Median normal | Median glaucoma | AUC for label | Spearman with shared logit | Spearman with single logit |
|---|---|---|---|---|---|
| Width (px) | 346 | 673 | 0.871 | -0.194 | -0.365 |
| File size (kB) | 17.8 | 42.6 | 0.819 | -0.317 | -0.420 |
| Mean red | 179.7 | 197.2 | 0.604 | -0.112 | -0.249 |
| Mean green | 107.2 | 84.3 | 0.272 | -0.181 | -0.106 |
| Mean blue | 31.6 | 17.5 | 0.278 | -0.147 | -0.121 |
| Brightness | 106.9 | 99.6 | 0.408 | -0.161 | -0.203 |
| Contrast | 21.8 | 18.7 | 0.393 | -0.302 | -0.262 |
| Laplacian variance | 13.3 | 5.3 | 0.046 | -0.158 | 0.160 |

Height gives the same result as width; 10 of 705 images are not square.

Verified findings:

- Original image size differs strongly between the groups. Normal widths range
  from 265 to 652 px (median 346). Glaucoma widths range from 178 to 1420 px
  (median 673). Width alone separates the groups with AUC 0.871, higher than
  the shared seed 42 model (0.5098).
- 203 of 396 glaucoma images are wider than every normal image.
- Within each label group, wider originals receive lower saved logits
  (Spearman for normal: -0.379 shared, -0.304 single; for glaucoma: -0.216
  shared, -0.241 single). Because glaucoma images tend to be wider, this
  relation works against correct ranking.
- Among glaucoma images, the image number in the filename correlates with
  width (Spearman 0.679); among normal images it does not (-0.137).
- Colour and sharpness also differ between groups. Laplacian variance depends
  strongly on the original pixel size, so it is not an independent finding.
- All images are RGB, contain no EXIF metadata, and share one JPEG
  quantization table (recorded per image by the script and summarized under
  `file_encoding` in `summary.json`), so these encoding settings do not differ
  by group.

Hypotheses, not tested here:

- The size difference may come from different cameras, crop sizes or
  collection batches for the two groups. The image number pattern is
  consistent with batches, but the dataset documentation reviewed so far does
  not describe this.
- Preprocessing resizes every image to 512 x 512, so small originals are
  enlarged and large originals are reduced. The two groups may therefore
  differ in sharpness and apparent scale for reasons unrelated to glaucoma.
- This could contribute to the below-chance single-task result (0.314), but
  that link is not shown by correlations alone.

Limitations: this is an exploratory check run after the external results were
seen. Correlations do not establish cause. No confidence intervals were
computed. No size-matched comparison is reported, because the size
distributions differ substantially and any size bins would be chosen after
seeing the data. Of the 396 glaucoma images, 168 are within the non-glaucoma
width range (265 to 652 px), 25 are narrower and 203 are wider. The check
does not verify the diagnoses or explain why the sizes differ.

## Fixed size-equalization test plan

Recorded on 3 December 2026, before running the test. This is a diagnostic
test of one candidate explanation, not a proposed change to the pipeline.

- Question: if every ACRIMA original is first reduced to the same pixel size,
  does the shared seed-42 model rank glaucoma above normal images better
  than with the current inputs? This tests whether the difference in original
  pixel size (and the resulting difference in effective resolution and
  sharpness) contributes to the poor ACRIMA ranking.
- Model: the approved shared seed-42 PyTorch checkpoint, with unchanged
  weights, normalization, calibration, threshold and margin. Glaucoma output
  only.
- Data: all 705 ACRIMA images. No other dataset is included, because the
  question is about the difference between the two ACRIMA label groups.
- Current condition: the stored processed images used in the frozen run.
- Size-equalized condition: for each original image, apply the existing
  `crop_fundus` function, resize to 265 x 265 with `cv2.INTER_AREA`, resize to
  512 x 512 with `cv2.INTER_AREA`, encode as JPEG with default settings (as
  in `scripts/preprocess_images.py`) and decode, all in memory. 265 px is the
  smallest original width in the normal group, fixed from the image property
  check, so no normal image is enlarged at the first resize. The 25
  glaucoma images narrower than 265 px are enlarged at that step. Only this
  one size is tested; no other sizes will be tried.
- Checks before the test: the current condition must reproduce the saved
  logits (stop if the maximum absolute difference exceeds 0.0001), and the
  same in-memory pipeline without the 265 px step must reproduce the stored
  processed images byte for byte (stop otherwise). Input hashes must match the
  frozen run manifest.
- Primary measure: paired change in AUROC, with a 95% interval from 2,000
  paired image-level bootstrap resamples (seed 42). Secondary: within-label
  Spearman correlation between original width and logit in each condition;
  sensitivity, specificity, referral rate and uncertain rate under the frozen
  settings, for information only.
- Reading the result: an increase whose interval excludes zero would support
  pixel size as one contributor. An interval that includes zero would give no
  evidence that it contributes. A decrease will be reported as it is.
  None of these outcomes would prove or rule out a cause: resizing also
  changes blur and compression, and it does not change framing or how much of
  the retina each crop shows. Labeling criteria remain untested.
- This is exploratory and informed by already-seen ACRIMA results. Save code,
  per-image predictions, input hashes and metrics in a new folder under
  `results/acrima_investigation/`. Do not replace frozen results.

## Size-equalization outcome

The fixed test ran on 3 December 2026, after the plan above was committed and
pushed (commit 28a5cc1). Full evidence and reproduction instructions are in
`results/acrima_investigation/size_equalization_20261203/README.md`.

- All checks passed: input hashes matched the frozen run, the in-memory
  preprocessing reproduced all 705 stored images byte for byte, and the
  current condition reproduced the saved logits exactly.
- ACRIMA AUROC changed from 0.5098 to 0.4985. The paired difference was
  -0.0113 (image-bootstrap 95% interval -0.0182 to -0.0047).
- Sensitivity changed from 14.65% to 16.41% and specificity from 83.17% to
  79.29% under the frozen settings.
- Within each label group, wider originals still received lower scores after
  equalization (Spearman -0.371 for normal and -0.182 for glaucoma, against
  -0.379 and -0.216 before).

Conclusion: the tested size adjustment did not improve ACRIMA ranking.
Under the rule fixed in the plan, this gives no support for differences in
pixel size as a contributor. It does not rule out resolution-related effects:
resizing to one size does not make sharpness exactly equal across images.
The relation between original width and score remained, which suggests it
may reflect image content (for example how much retina each crop shows or the
apparent scale of the optic disc). That suggestion is a hypothesis and was
not tested. This is exploratory evidence from one seed.

## Score change by original width

Checked on 3 December 2026, after both the half-scale experiment and the
size-equalization test had been seen. No model was run. This is a post-hoc,
exploratory comparison of saved outputs.

Method: `scripts/acrima_scale_gain_by_width.py` joins the saved ACRIMA
predictions of `scale_pilot_20261202` and `size_equalization_20261203` with
the original widths from `image_properties_20261203`. The script first checks
that both saved runs contain identical current logits. Output:
`results/acrima_investigation/scale_gain_by_width_20261203/summary.json`.

Within-label Spearman correlation between original width and logit:

| Input | Normal | Glaucoma | AUROC |
|---|---|---|---|
| Current | -0.379 | -0.216 | 0.5098 |
| Size-equalized (265 px step) | -0.371 | -0.182 | 0.4985 |
| Half-scale on black canvas | +0.119 | +0.100 | 0.6575 |

Logit change from current to half-scale, glaucoma images grouped by the
non-glaucoma width range (265 to 652 px), compared with all 309 normal images:

| Glaucoma group | n | Median change | AUROC current | AUROC half-scale |
|---|---|---|---|---|
| Narrower than every normal image | 25 | +0.22 | not computed (n < 50) | not computed |
| Within the normal width range | 168 | +1.41 | 0.523 | 0.635 |
| Wider than every normal image | 203 | +2.47 | 0.465 | 0.669 |

The median change for normal images was +0.25.

Verified findings:

- In the half-scale experiment, glaucoma images gained more score than normal
  images (median +1.80 against +0.25).
- In both groups, wider originals gained more (Spearman between width and
  change: +0.477 normal, +0.301 glaucoma).
- The negative relation between width and score largely disappeared after
  half-scaling, but remained after size equalization.
- Glaucoma images within the normal width range also gained score, and their
  AUROC against all normal images rose from 0.523 to 0.635. The half-scale
  improvement is therefore not only a result of the size difference between
  the groups.

Interpretation (hypothesis, not tested directly): taken together, the two
tests suggest that the scale of the image content (for example how large the
optic disc and nearby structures appear, compared with the wider retinal
photographs used in training) contributes to the poor ACRIMA scores, while
the tested size adjustment did not help. This is the leading explanation from
this investigation, but it is not proven. The half-scale change also adds a black border and reduces
resolution, the width groups come from the data, all results are from one
seed, and labeling criteria remain untested.

## Fixed seed replication plan for the half-scale experiment

Recorded on 3 December 2026, before running. The half-scale result so far
comes from one model. ACRIMA AUROC varies widely across models and seeds
(0.314 to 0.642), so the result may be partly model-specific.

- Question: does the half-scale change improve ACRIMA ranking across the
  released glaucoma models, not only the shared seed-42 model?
- Models: all six released glaucoma models (shared and single-task, seeds 42,
  43 and 44), loaded from the checkpoints whose SHA-256 hashes are recorded
  in `results/external/frozen_run_20261030/run_manifest.json`. Stop if any
  hash differs. The shared seed-42 model is rerun as a reproduction check of
  the pilot and is not counted as new evidence.
- Data and transformation: exactly as in the pilot. All 705 ACRIMA and 650
  ORIGA processed images; each is scored unchanged and after resizing to
  256 x 256 with `cv2.INTER_AREA`, centered on a black 512 x 512 canvas.
- Settings: each model's own frozen Platt parameters, threshold and margin
  from `results/calibration/frozen_settings.json`. Nothing is fitted or
  tuned.
- Checks: for every model, unchanged-image logits must reproduce the saved
  frozen logits (stop if the maximum absolute difference exceeds 0.0001).
  For shared seed 42, half-scale logits must also match the pilot within
  0.0001.
- Primary measure: paired ACRIMA AUROC change for each model, with a 95%
  interval from 2,000 paired image-level bootstrap resamples (seed 42).
  Also report ORIGA AUROC change, and ACRIMA and ORIGA sensitivity,
  specificity and referral rate under the frozen settings.
- Reading rule, applied to the five models other than shared seed 42:
  if at least four show an ACRIMA AUROC increase whose interval is above
  zero, the improvement is described as consistent across models. If at
  most one does, the pilot result is described as not replicated. Otherwise
  it is described as mixed. All six results are reported either way.
- This replication does not change the conclusion that the half-scale change
  is not a drop-in fix, and it cannot prove a cause. It is exploratory and
  informed by already-seen ACRIMA results. Results go in a new folder under
  `results/acrima_investigation/`; frozen results are not replaced.

## Seed replication outcome

The fixed replication ran on 3 December 2026 (local time), after the plan
above was committed and pushed (commit 4ff30fb). Full evidence and
reproduction instructions are in
`results/acrima_investigation/scale_seed_replication_20261203/README.md`.

- All checks passed: settings, checkpoints, labels and images matched the
  frozen run; every model reproduced its saved logits exactly; shared seed 42
  reproduced the pilot exactly.

ACRIMA AUROC, original to half-scale (change and 95% interval):

| Model | Original | Half-scale | Change [95% interval] |
|---|---|---|---|
| Shared 42 (reproduction check) | 0.5098 | 0.6575 | +0.1477 [+0.1002, +0.1936] |
| Shared 43 | 0.6418 | 0.6572 | +0.0154 [-0.0386, +0.0670] |
| Shared 44 | 0.5136 | 0.6139 | +0.1003 [+0.0660, +0.1335] |
| Single 42 | 0.3144 | 0.6141 | +0.2997 [+0.2573, +0.3415] |
| Single 43 | 0.5048 | 0.6794 | +0.1746 [+0.1313, +0.2144] |
| Single 44 | 0.4042 | 0.6143 | +0.2101 [+0.1571, +0.2636] |

- Reading rule: four of the five newly tested models had an interval above
  zero, so the improvement is described as consistent across models. ACRIMA
  AUROC increased numerically for all six models, with intervals above zero
  for five of six. Shared seed 43, which had the highest original AUROC, had
  a small increase whose interval includes zero.
- ORIGA AUROC changes were small for five models (intervals include zero).
  Single-task seed 42 decreased from 0.7795 to 0.7204 (-0.0592, interval
  -0.1016 to -0.0161).
- Decision performance under the frozen thresholds changed differently across
  models. ORIGA referral rates rose sharply for shared 42 (41.38% to 91.85%),
  single 43 (40.46% to 78.15%) and single 44 (29.23% to 88.77%), and fell for
  the other three. ACRIMA sensitivity fell for shared 44 (22.98% to 9.09%) and
  single 42 (84.60% to 10.10%) and rose for the others.

Conclusion: reducing image scale and adding black padding improved ACRIMA
AUROC across all six models, with confidence intervals above zero for five.
This supports sensitivity to image presentation as a contributor to the
performance drop. However, scale, padding and resolution effects remain
combined, so the experiment does not isolate a single cause. Referral
performance under the frozen thresholds sometimes deteriorated, making the
transformation unsuitable as a direct deployment change. These are
exploratory replications on the same datasets, not independent confirmation
on new data.

## Possible next steps

Not part of this story. Listed for team discussion; none has been tested, and
neither is expected to improve results with certainty. ACRIMA has now been
used throughout this investigation, so it should not be used to design or
tune a fix and then to measure that fix.

- **Image-type check in the app (team decision).** Before scoring, detect
  inputs that look like close-up optic-disc crops rather than wider retinal
  photographs, and return an "image type not supported" message instead of a
  prediction. This would not improve the model, but could avoid unreliable
  results on this kind of input. How to detect such images, and how often
  the check would wrongly reject standard photographs, would need to be
  designed and tested on data other than ACRIMA.
- **Scale augmentation during training (research follow-up).** Train new
  models with random zoom in and out, so they see structures at different
  scales. This addresses the framing sensitivity found here, but would
  require new training, new calibration on development data and a new
  frozen evaluation, and would replace the approved model only with team
  approval. A fair test of whether it reduces the framing effect would need
  external data not used in this investigation.

## Review status

- Baseline arithmetic, local label consistency, paths and preprocessing:
  checked. The filename convention was confirmed from the authors' dataset
  Readme on 3 December 2026. This confirms the naming rule, not each
  diagnosis.
- Initial score and visual investigation: documented; causal explanation
  remains unresolved.
- Original image property check (3 December 2026): documented. Original
  image size differs strongly between label groups and relates to the saved
  scores; the cause of the size difference is unknown.
- Size-equalization test (3 December 2026): planned before running,
  completed and documented. The tested size adjustment did not improve
  ACRIMA ranking; resolution-related effects are not ruled out.
- Score change by original width (3 December 2026, post-hoc): documented.
  It links the size finding with the half-scale result and points to the
  scale of image content as the leading, unproven explanation.
- Seed replication of the half-scale experiment (3 December 2026): planned
  before running, completed and documented for all six glaucoma models,
  including the ORIGA deterioration for single-task seed 42.
- One fixed potential improvement: implemented, tested and evaluated, with
  both benefits and adverse effects reported.
- Findings and limitations: documented for team review. Story closure
  remains for review;
  no Jira status or production deployment was changed by this experiment.
