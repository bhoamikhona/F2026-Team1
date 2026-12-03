
# SCRUM-108: Evaluation Integration

## 1. Purpose

This task connects the existing internal and external evaluation
evidence to the application model through verified model identity,
frozen calibration settings, artifact integrity, and source-code
provenance.

The implementation preserves the approved training and evaluation
workflows without repeating the completed evaluations.

## 2. Implementation

The following isolated files were introduced:

- `scripts/verify_evaluation_integration.py`
- `tests/test_evaluation_integration.py`
- `documents/evaluation/evaluation_integration.md`

The verification script reuses the approved SCRUM-107 components:

- `backend/real_model/calibration.py`
- `backend/real_model/metadata.py`

No existing model, evaluation, backend, frontend, database,
or calibration files were modified.

## 3. Model and Calibration Provenance

The application uses the approved shared two-head ResNet-50
model trained with seed 42.

| Parameter | Value |
|---|---|
| Model architecture | Shared two-head ResNet-50 |
| Seed | 42 |
| Calibration method | Platt scaling |
| Application runtime | ONNX Runtime |
| Application model ID | shared-resnet50-seed42-task12-onnx-v1 |
| Mock model | False |

### Training commit

`3836f00f11d9ce1189c349a39591eaa0753795de`

### Original checkpoint

`checkpoints/task11/shared/shared_seed_42_best.pt`

### Checkpoint SHA-256

`9c4b9e7b4de308dd428af3f22a1eae0b5f3d857aa91464067c7e287b7dc910c7`

### Frozen calibration SHA-256

`d1d97e58e25d32892527db0ad459a7b9d555391e5abda924ff33f1700f14db71`

The calibration fingerprint uses LF-normalized file bytes.

### ONNX SHA-256

`45b03285b61dda12eb02091dd1ae51c58012dd2e4305e4035d924976dc092d5e`

### Condition-specific calibration

| Parameter | Cataract | Glaucoma |
|---|---:|---:|
| Platt scale | 0.963153294487912 | 0.462037431009386 |
| Platt offset | -2.9092682403195282 | -3.698524127813093 |
| Threshold | 0.05983278334695957 | 0.014734399926332933 |
| Uncertainty margin | 0.04416100366427216 | 0.0012025481990117094 |

All values match the approved frozen Task 12 settings and the
retrieved application metadata.

## 4. Internal Evaluation Integration

The completed internal evaluation artifacts are located in:

`results/task13/internal_test/`

The verification confirms:

- Completed evaluation status.
- Expected population of 1,036 eyes from 522 patients.
- All 12 expected prediction artifacts.
- Recorded row counts of 1,036 per prediction artifact.
- SHA-256 integrity of all 12 prediction files.
- Matching shared seed-42 checkpoint fingerprint.
- Matching frozen calibration fingerprint.
- Source-code consistency with the original evaluation
  and statistical analysis commits.

### Internal evaluation execution commit

`43abb029396acec4a96184d1e986587c632af6f5`

### Internal statistical analysis source commit

`b5cd34bb84bf7d83bf7d14972a3e9c6b5dc739ef`

The internal execution commit is established through the
original evaluation pull request rather than a commit field
in the internal run manifest.

References:

- [Internal evaluation implementation - PR 74](https://github.com/htmw/F2026-EyeQ/pull/74)
- [Completed internal evaluation - PR 76](https://github.com/htmw/F2026-EyeQ/pull/76)
- [Internal statistical analysis - PR 79](https://github.com/htmw/F2026-EyeQ/pull/79)

## 5. External Evaluation Integration

The completed external evaluation artifacts are located in:

`results/external/frozen_run_20261030/`

The verification confirms:

- Completed evaluation status.
- Original external execution commit.
- Matching frozen calibration fingerprint.
- Matching internal and external checkpoint fingerprint sets.
- SHA-256 integrity of all four original result artifacts.
- Source-code consistency for the external evaluation
  and external metrics implementations.

### External evaluation execution commit

`cd357921e6e47a3982751adf42a2afe009330f8c`

### Verified artifacts

| Artifact | Verification |
|---|---|
| predictions.csv | Passed |
| metrics.csv | Passed |
| calibration_bins.csv | Passed |
| external_results.md | Passed |

The existing external run manifest records the execution
commit and artifact fingerprints.

Reference:

- [External evaluation protocol - PR 81](https://github.com/htmw/F2026-EyeQ/pull/81)

## 6. Live Application Verification

The deployed Cloud Run backend was checked using its
authenticated `GET /model` endpoint.

Backend:

https://eyeq-backend-138339220996.us-west1.run.app

The endpoint returned HTTP 200 and identified the active
model as:

`shared-resnet50-seed42-task12-onnx-v1`

The actual response was downloaded locally and supplied
to the verification script.

The automated comparison confirmed:

| Verification | Result |
|---|---|
| Application model ID | Passed |
| Non-mock model status | Passed |
| ONNX runtime | Passed |
| ONNX fingerprint | Passed |
| Original checkpoint path | Passed |
| Original checkpoint fingerprint | Passed |
| Seed | Passed |
| Calibration method | Passed |
| Calibration fingerprint | Passed |
| Calibration hash representation | Passed |
| Disease-specific thresholds | Passed |
| Disease-specific uncertainty margins | Passed |
| Platt calibration coefficients | Passed |

No image screening or model inference was performed
as part of this verification.

The downloaded response is not required to be committed
to the repository. Authentication credentials and session
tokens must not be included in project artifacts.

## 7. Reproduction Instructions

Run the verification from the repository root using
a checkout containing the referenced Git commits.

### Verify existing evaluation evidence

```bash
python -B scripts/verify_evaluation_integration.py
```

This verifies the existing training, calibration, internal
evaluation, and external evaluation evidence.

Application metadata comparison remains pending when
no application response is supplied.

### Verify application metadata

Retrieve the authenticated `GET /model` response and
save the JSON response outside the repository.

```bash
python -B scripts/verify_evaluation_integration.py \
  --application-metadata /path/to/model_metadata.json
```

This additionally verifies the supplied application
metadata against the approved evaluation provenance.

The script returns a nonzero exit status when a checked
requirement fails.

Neither command performs model inference, training,
metric recomputation, or database writes.

## 8. Regression Testing

The following command was executed:

```bash
python -B -m pytest tests/test_evaluation_integration.py \
  -v -p no:cacheprovider
```

### Test environment

- Platform: macOS (Darwin)
- Python: 3.11.9
- pytest: 9.1.1

### Results

| Test category | Passed |
|---|---:|
| Approved calibration fingerprint | 1/1 |
| Valid application metadata | 1/1 |
| Invalid model identity | 2/2 |
| Invalid application provenance | 8/8 |
| Invalid thresholds and margins | 4/4 |
| Invalid Platt coefficients | 4/4 |
| Missing provenance field | 1/1 |
| Artifact integrity and path validation | 4/4 |
| Internal and external evaluation evidence | 2/2 |
| Total | 27/27 |

Observed result:

```text
27 passed in 0.12s
```

No failures or skipped tests were reported.

Intentional failure tests use synthetic metadata and
temporary artifacts rather than modifying approved results.


### Combined Regression Testing

The new SCRUM-108 tests were executed alongside the
previously approved model calibration, screening,
calibration provenance, and heatmap tests.

| Test suite | Passed |
|---|---:|
| Evaluation integration | 27/27 |
| Real model calibration | 9/9 |
| Real model screening | 16/16 |
| Calibration provenance | 7/7 |
| Cataract heatmaps | 7/7 |
| Glaucoma heatmaps | 7/7 |
| Total | 73/73 |

Observed result:

    73 passed in 5.33s

No failures or skipped tests were reported.

This targeted regression suite confirms compatibility
with the tested existing components. It does not
represent the entire repository test suite.

No internal or external evaluation was rerun.


### Final Verification and Regression Results

The verification was extended to include:

- Internal statistical analysis manifest.
- Per-seed AUROC and confidence interval results.
- Aggregated seed summary results.
- Source prediction and manifest fingerprints.
- Frozen calibration fingerprint consistency.
- Bootstrap configuration verification.
- Graceful rejection of malformed application provenance.

Internal statistical analysis results publication commit:

`a17df8c`

All three statistical analysis artifacts match the
original results publication commit.

The updated verifier successfully checked 19 evaluation
artifacts and the supplied Cloud Run model metadata.

| Test suite | Passed |
|---|---:|
| Evaluation integration | 32/32 |
| Existing approved regression tests | 46/46 |
| Total | 78/78 |

Final observed result:

    78 passed in 4.99s

No failures or skipped tests were reported.
No training or evaluation was rerun.

## 9. Scope and Limitations

This implementation verifies the provenance connection
between the existing evaluation evidence and the model
metadata returned by the deployed application.

It does not independently establish numerical equivalence
between PyTorch and ONNX predictions.

The existing ONNX validation work is maintained separately
under PR 121. Its reported validation results include one
cataract classification difference among 1,024 validation
eyes and differences in regenerated preprocessing hashes.

The application's `commit` field was null in the retrieved
response. The original training and evaluation commits
are therefore documented using the existing repository
records and evaluation manifests.

The verification checks the recorded internal prediction
row counts and file fingerprints. It does not independently
recompute the reported statistical metrics.

The internal statistical analysis source is checked against
its recorded execution commit. The analysis manifest and
both generated CSV files are compared with their original
results publication commit using LF-normalized bytes.
Statistical metrics are not independently recomputed.

The ONNX fingerprint is compared against the application's
reported metadata. The deployed ONNX binary is not
downloaded or independently hashed by this script.

Application metadata verification applies to the supplied
response and should be repeated after deployment changes.

Reference:

- [ONNX application integration - PR 121](https://github.com/htmw/F2026-EyeQ/pull/121)

## 10. Preservation of Existing Work

The following remain unchanged:

- Approved training scripts and model checkpoints.
- Frozen Task 12 calibration settings.
- Internal and external evaluation implementations.
- Original prediction files and evaluation results.
- Existing backend and frontend implementations.
- Database schemas and screening records.

No internal or external evaluation was rerun.

## 11. Conclusion

The local verification and regression tests demonstrate
that the existing evaluation evidence and the retrieved
application metadata reference the same approved shared
seed-42 checkpoint and frozen calibration configuration.

The implementation provides a repeatable, read-only
provenance verification mechanism for SCRUM-108.

Full application screen testing and results commit
tagging remain separate responsibilities under SCRUM-109
and SCRUM-110, respectively.


## ONNX Integration Verification

Following Scrum Master feedback, SCRUM-108 verifies the
connection between existing PyTorch evaluation evidence
and the ONNX application implementation.

### Verified ONNX evidence

- Source commit: b367fc2 (PR #121).
- Model version: shared-resnet50-seed42-task12-onnx-v1.
- ONNX SHA-256:
  45b03285b61dda12eb02091dd1ae51c58012dd2e4305e4035d924976dc092d5e.
- Frozen calibration SHA-256:
  d1d97e58e25d32892527db0ad459a7b9d555391e5abda924ff33f1700f14db71.

The verifier reads source constants without importing
or executing the ONNX runtime. It checks the frozen
calibration file and existing validation report.

### Existing ONNX validation findings

| Measure | Cataract | Glaucoma |
|---|---:|---:|
| Validation eyes | 1024 | 1024 |
| Classification agreement | 99.90% | 100% |
| Classification changes | 1 | 0 |
| Referral changes | 1 | 0 |
| Disease-positive referral changes | 0 | 0 |

Of the 1024 preprocessing hashes, 744 matched and 280
differed.

One negative cataract case (987_left.jpg) changed from
uncertain to no concern. The discrepancy cannot be
attributed solely to ONNX conversion because preprocessing
also differed.

These checks verify existing evidence and declared
fingerprints. They do not independently verify the ONNX
binary or establish numerical equivalence.

### Reproduction before PR #121 is merged

    python -B scripts/verify_evaluation_integration.py --onnx-ref b367fc2

Optional application metadata comparison:

    python -B scripts/verify_evaluation_integration.py --onnx-ref b367fc2 --application-metadata "$HOME/Downloads/eyeq_live_model_metadata.json"

After PR #121 is merged and the working branch is updated,
the verifier can read ONNX evidence directly from the
working tree without the --onnx-ref argument.

### Updated regression verification

- Evaluation integration tests: 37 passed.
- Existing regression tests: 46 passed.
- Combined result: 83 passed in 5.27 seconds.
- Existing evaluation artifacts verified: 19.
- Training, inference and evaluation reruns: none.
- Existing teammate files modified: none.

### Merge dependency

SCRUM-108 targets main as confirmed by the Scrum Master.
PR #121 must be merged first. Final verification against
the merged ONNX implementation remains pending.
