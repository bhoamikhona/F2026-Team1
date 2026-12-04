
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
- `.gitattributes`

The verification script reuses the approved SCRUM-107 components:

- `backend/real_model/calibration.py`
- `backend/real_model/metadata.py`

No existing model, evaluation, backend, frontend, database,
or calibration files were modified by SCRUM-108.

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
a checkout containing the referenced Git commits and
the merged ONNX implementation from PR #121.

### Verify existing evaluation evidence

```bash
python -B scripts/verify_evaluation_integration.py
```

This verifies the existing training, calibration, internal
evaluation, internal statistical analysis, external evaluation,
and ONNX validation evidence.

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

### Windows Checkout Compatibility

The repository includes the following `.gitattributes` rule:

```gitattributes
results/** -text
```

This prevents Git from automatically converting line endings
in tracked results files, preserving their original bytes
and SHA-256 fingerprints.

Existing Windows checkouts created before this rule was
introduced may still contain previously converted files.
Pulling the updated repository alone may not restore them.

The recommended recovery procedure is to preserve any
uncommitted work and create a fresh clone of the repository
at a revision containing the updated `.gitattributes` rule,
the SCRUM-108 verification files, and the merged ONNX
implementation.

Run the evaluation verification script from the new checkout:

```bash
python -B scripts/verify_evaluation_integration.py
```

Do not manually normalize or regenerate evaluation artifacts
to resolve fingerprint mismatches.

Windows compatibility was independently verified by Smit
on December 4, 2026. All 87 regression tests passed, and all
131 tracked files under the results directory retained
their original byte content in a fresh Windows checkout.

Reference:

- [Windows re-review - PR 123](https://github.com/htmw/F2026-EyeQ/pull/123#pullrequestreview-6186210254)

## 8. Regression Testing

The following command was executed during the initial
implementation:

```bash
python -B -m pytest tests/test_evaluation_integration.py \
  -v -p no:cacheprovider
```

### Test environment

- Platform: macOS (Darwin)
- Python: 3.11.9
- pytest: 9.1.1

### Initial Results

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

### Extended Verification and Regression Results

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

Observed result:

    78 passed in 4.99s

No failures or skipped tests were reported.
No training or evaluation was rerun.

## 9. Scope and Limitations

This implementation verifies the provenance connection
between the existing evaluation evidence and the model
metadata returned by the deployed application.

It does not independently establish numerical equivalence
between PyTorch and ONNX predictions.

The existing ONNX validation work was implemented separately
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
reported metadata and the declared ONNX source fingerprint.
The deployed ONNX binary is not downloaded or independently
hashed by this script.

Application metadata verification applies to the supplied
response and should be repeated after deployment changes.

Reference:

- [ONNX application integration - PR 121](https://github.com/htmw/F2026-EyeQ/pull/121)

## 10. Preservation of Existing Work

The following remain unchanged by SCRUM-108:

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

- Original source commit: b367fc2 (PR #121).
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

### Historical reproduction before PR #121 merge

    python -B scripts/verify_evaluation_integration.py --onnx-ref b367fc2

Optional application metadata comparison:

    python -B scripts/verify_evaluation_integration.py --onnx-ref b367fc2 --application-metadata "$HOME/Downloads/eyeq_live_model_metadata.json"

These commands are retained for historical reproducibility.

Following the merge of PR #121 and synchronization with
main, the verifier reads ONNX evidence directly from the
working tree without the `--onnx-ref` argument.

### Updated regression verification

- Evaluation integration tests: 37 passed.
- Existing regression tests: 46 passed.
- Combined result: 83 passed in 5.27 seconds.
- Existing evaluation artifacts verified: 19.
- Original training, inference and evaluation reruns: none.
- Existing teammate files modified by SCRUM-108: none.

### Cross-platform review corrections

Following the review feedback received in PR #123,
the cross-platform compatibility corrections were
implemented in commit `4877e01`.

The corrections include:

- Addition of the repository-level `.gitattributes` rule
  `results/** -text` to preserve original results file bytes.
- Correction of CRLF-to-LF normalization in the ONNX
  frozen calibration fingerprint verification.
- Four additional regression test cases covering LF and
  CRLF calibration compatibility, preservation of original
  CRLF evaluation artifacts, and rejection of artifacts
  with converted line endings.

The original evaluation artifacts and frozen calibration
files were not modified.

Following these corrections, the targeted regression
suite passed locally:

    87 passed in 5.38s

### Final Verification After PR #121 Merge

Date: December 4, 2026.

PR #121 was merged into main at commit `596db5a`.
The SCRUM-108 feature branch was synchronized with the
updated main branch without merge conflicts.

The evaluation verifier was executed directly against
the merged ONNX working-tree files without requiring
the historical `--onnx-ref` argument.

```bash
python -B scripts/verify_evaluation_integration.py
```

The verification confirmed:

- Internal prediction artifacts: 12/12 verified.
- Internal statistical analysis artifacts: 3/3 verified.
- External evaluation artifacts: 4/4 verified.
- Total evaluation artifacts: 19/19 verified.
- ONNX source and calibration provenance: Passed.
- Existing ONNX validation report: Passed.

Application metadata comparison was pending during
this execution because no metadata response was supplied.

The previously downloaded Cloud Run response was then
supplied to the verifier:

```bash
python -B scripts/verify_evaluation_integration.py \
  --application-metadata "$HOME/Downloads/eyeq_live_model_metadata.json"
```

All checked requirements passed, including application
metadata compatibility.

The local application metadata comparison used the
previously downloaded Cloud Run response rather than
issuing a new request to the deployed application.

Metadata agreement does not establish numerical
equivalence of ONNX predictions.

### Final Regression Testing

The following targeted regression command was executed
after synchronizing with the merged ONNX implementation:

```bash
python -B -m pytest tests/test_evaluation_integration.py \
  tests/test_real_model_calibration.py \
  tests/test_real_model_screening.py \
  tests/test_calibration_provenance.py \
  tests/test_cataract_heatmaps.py \
  tests/test_glaucoma_heatmaps.py \
  -q -p no:cacheprovider
```

| Test suite | Passed |
|---|---:|
| Evaluation integration | 41/41 |
| Real model calibration | 9/9 |
| Real model screening | 16/16 |
| Calibration provenance | 7/7 |
| Cataract heatmaps | 7/7 |
| Glaucoma heatmaps | 7/7 |
| Total | 87/87 |

Observed result:

    87 passed in 5.33s

No failures or skipped tests were reported.

This is a targeted regression suite and does not
represent the entire repository test suite.

### Independent Review and Approval

On December 4, 2026, Smit independently confirmed
that all 87 regression tests passed on Windows and
that all 131 tracked results files retained their
original byte content in a fresh checkout.

The previously reported line-ending issues were resolved.

The Windows verification also passed using the actual
ONNX working-tree files after locally combining PR #123
with the updated main containing merged PR #121.

No historical ONNX reference or manual normalization
was required.

The Windows checkout guidance in Section 7 addresses
the remaining documentation recommendation.

The deployed application metadata comparison remained
pending on the Windows reviewer's side.

On December 4, 2026, the Scrum Master independently
confirmed that all 41 evaluation integration tests
passed and that the final verification passed against
the live Cloud Run application.

The Scrum Master approved PR #123 to proceed with
merging following the merge of PR #121.

The approval applies to the reviewed implementation
at commit `4877e01`.

References:

- [Windows re-review - PR 123](https://github.com/htmw/F2026-EyeQ/pull/123#pullrequestreview-6186210254)
- [Scrum Master approval - PR 123](https://github.com/htmw/F2026-EyeQ/pull/123#issuecomment-7418411499)

### Merge Dependency Resolution

SCRUM-108 targets main as confirmed by the Scrum Master.

The dependency on PR #121 has been resolved.

The final feature branch comparison against the updated
main branch confirmed that SCRUM-108 introduces only
the following four files:

- `.gitattributes`
- `documents/evaluation/evaluation_integration.md`
- `scripts/verify_evaluation_integration.py`
- `tests/test_evaluation_integration.py`

No existing teammate implementation files or original
evaluation artifacts were modified by SCRUM-108.

The standalone provenance verifier does not execute
model inference, training, evaluation, statistical
analysis, or ONNX validation workflows.

The targeted regression suite was executed separately.

No original training or evaluation workflow was rerun.

Final verification has passed within the documented
scope. PR #123 can proceed through the approved merge
workflow following the final documentation review.

References:

- [ONNX application integration - PR 121](https://github.com/htmw/F2026-EyeQ/pull/121)
- [Evaluation integration - PR 123](https://github.com/htmw/F2026-EyeQ/pull/123)
