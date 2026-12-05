# SCRUM-109: Real Model Application Testing

## 1. Purpose

This task verifies the integration of the trained cataract and glaucoma
detection model within the deployed DUAL application.

Testing focuses on the screening workflow, disease-specific calibrated
predictions, uncertainty classification, referral recommendations,
Grad-CAM visualizations, screening record retrieval,
patient-level bilateral screening review, and PDF summary export.

The testing complements the real-model integration completed under
SCRUM-107 and the evaluation provenance verification completed under
SCRUM-108.

Particular attention is given to verifying that uncertain predictions
are presented as valid screening outcomes requiring referral, in
accordance with the frozen Task 12 decision rules.

## 2. Testing Environment

Manual application testing was performed on December 4–5, 2026,
using the deployed application.

| Component | Configuration |
|---|---|
| Frontend | Vercel |
| Backend | Google Cloud Run |
| Database | Supabase PostgreSQL |
| Inference runtime | ONNX Runtime |
| Model architecture | Shared two-head ResNet-50 |
| Training seed | 42 |
| Calibration method | Platt scaling |
| Calibration settings | Frozen Task 12 configuration |
| Application model ID | shared-resnet50-seed42-task12-onnx-v1 |
| Repository baseline | 5eeca64 |
| Backend during SCR-0030 and SCR-0031 testing | b367fc2 |
| Backend after December 5 redeployment | 5eeca64 |
| Testing method | Manual end-to-end application testing |

Application:

https://dual-eyeq-frontend.vercel.app/

The repository baseline includes the merged ONNX integration
(PR #121) and evaluation integration (PR #123).

The two uncertainty screenings were executed against the Cloud Run
backend built from commit `b367fc2` (PR #121). Cloud Run was
redeployed from main at commit `5eeca64` on December 5, 2026.

The model and calibration settings remained unchanged between
these deployments. The backend deployment commits were confirmed
during integration review. The exact deployed frontend commit
was not independently established.

## 3. Testing Methodology

### Test inputs

The newly executed uncertainty tests used original ODIR-5K fundus
images belonging to the project's validation split.

| Test case | Image | Eye | Expected target outcome |
|---|---|---|---|
| TC-04 | 833_left.jpg | Left (OS) | Cataract uncertain, refer |
| TC-05 | 872_right.jpg | Right (OD) | Glaucoma uncertain, refer |

Original image paths:

- `data/Internal/ODIR-5K/Training Images/833_left.jpg`
- `data/Internal/ODIR-5K/Training Images/872_right.jpg`

Although the source directory is named `Training Images`, both
selected eyes belong to the project's validation split.

Original images were used to exercise the application's existing
image processing and inference workflow.

No synthetic image modifications or manual changes to the model
inputs were introduced during testing.

### Application workflow

The testing procedure consisted of:

1. Accessing the deployed application using an existing demonstration
   clinician account.
2. Selecting the existing demonstration patient P-003.
3. Selecting the corresponding eye and uploading the original
   fundus image.
4. Submitting the image for screening.
5. Verifying image quality assessment.
6. Inspecting cataract and glaucoma classifications.
7. Verifying the overall referral recommendation.
8. Inspecting both disease-specific Grad-CAM heatmaps.
9. Reviewing the detailed screening record.
10. Verifying screening history and retrieval of a completed screening.
11. Reviewing the bilateral screening results on the Patient page.
12. Exporting and inspecting the screening summary PDF.

### Frozen calibration settings

The following values correspond to the frozen Task 12 configuration
previously verified under SCRUM-108.

| Parameter | Cataract | Glaucoma |
|---|---:|---:|
| Classification threshold | 0.05983278334695957 | 0.014734399926332933 |
| Uncertainty margin | 0.04416100366427216 | 0.0012025481990117094 |
| Platt scale | 0.963153294487912 | 0.462037431009386 |
| Platt offset | -2.9092682403195282 | -3.698524127813093 |

### Classification decision rule

For each disease:

- `p` is the calibrated prediction score.
- `t` is the frozen classification threshold.
- `m` is the disease-specific uncertainty margin.

The classification rule is:

    if abs(p - t) <= m:
        Uncertain, refer
    elif p >= t:
        Refer
    else:
        No concern

The uncertainty condition is evaluated before the threshold-based
classification.

The overall screening recommendation requires referral when either
disease produces a referral or uncertainty outcome.

An uncertain prediction is a valid screening outcome and does not
represent an application error.

## 4. Prediction Scenario Coverage

Five prediction scenarios were considered for application verification.

| Test ID | Scenario | Cataract | Glaucoma | Overall | Verification |
|---|---|---|---|---|---|
| TC-01 | Normal screening | No concern | No concern | No concern | Previously reported as passed |
| TC-02 | Cataract referral | Refer | No concern | Refer | Previously reported as passed |
| TC-03 | Glaucoma referral | No concern | Refer | Refer | Previously reported as passed |
| TC-04 | Cataract uncertainty | Uncertain, refer | No concern | Refer | Passed in current session |
| TC-05 | Glaucoma uncertainty | No concern | Uncertain, refer | Refer | Passed in current session |

The first three scenarios had previously been reported as successful.
Corresponding outcomes were also observed in the existing screening
history.

The two uncertainty scenarios were newly executed during the current
testing session and documented with direct screenshot evidence.

The first three scenarios were not independently rerun during this
session.

## 5. Cataract Uncertainty Testing

### Test input

| Parameter | Value |
|---|---|
| Test ID | TC-04 |
| Image | 833_left.jpg |
| Patient ID | P-003 |
| Eye | Left (OS) |
| Screening ID | SCR-0030 |
| Expected cataract result | Uncertain, refer |
| Expected glaucoma result | No concern |
| Expected overall result | Refer |

### Image upload

The original fundus image was selected through the application
upload interface.

The patient identifier, selected eye, image filename, and image
preview were checked before submission.

![Cataract uncertainty image upload](screenshots/cataract_uncertain_upload.png)

*Figure 1. Cataract uncertainty image selection and preview.*

### Screening result

The screening completed successfully and returned the following
results.

| Parameter | Observed result |
|---|---|
| Screening ID | SCR-0030 |
| Image quality | Passed |
| Cataract classification | Uncertain, refer |
| Glaucoma classification | No concern |
| Overall recommendation | Refer |
| Cataract calibrated score | 0.05442301 |
| Glaucoma calibrated score | 0.01017510 |
| Cataract threshold | 0.05983278 |
| Cataract uncertainty margin | 0.04416100 |
| Cataract distance from threshold | 0.00540977 |

The cataract prediction was classified as uncertain, while the
glaucoma prediction was classified as No concern.

The overall screening recommendation was Refer.

![Cataract uncertainty result](screenshots/cataract_uncertain.png)

*Figure 2. Cataract uncertainty screening result and cataract heatmap.*

### Condition-specific visualization

The glaucoma heatmap was selected after inspecting the cataract
heatmap.

The application displayed the corresponding condition-specific
visualization without changing the screening classifications
or overall recommendation.

![Glaucoma heatmap for SCR-0030](screenshots/cataract_uncertain_glaucoma_heatmap.png)

*Figure 3. Glaucoma heatmap for screening SCR-0030.*

### Detailed screening record

The detailed screening record displayed the image quality result,
calibrated predictions, classification thresholds, uncertainty
margin, distance from the threshold, and model identifier.

The displayed model version was:

`shared-resnet50-seed42-task12-onnx-v1`

![Cataract uncertainty detailed record](screenshots/cataract_uncertain_full_record.png)

*Figure 4. Detailed screening record for cataract uncertainty.*

### Test result

The observed cataract and glaucoma classifications and the overall
referral recommendation matched the expected results.

Image upload, screening completion, image quality assessment,
condition-specific visualization, and detailed record access
were successful.

**TC-04 result: PASS**

## 6. Glaucoma Uncertainty Testing

### Test input

| Parameter | Value |
|---|---|
| Test ID | TC-05 |
| Image | 872_right.jpg |
| Patient ID | P-003 |
| Eye | Right (OD) |
| Screening ID | SCR-0031 |
| Expected cataract result | No concern |
| Expected glaucoma result | Uncertain, refer |
| Expected overall result | Refer |

### Screening result

The original right-eye fundus image was uploaded using the existing
application workflow.

The screening completed successfully and returned the following
results.

| Parameter | Observed result |
|---|---|
| Screening ID | SCR-0031 |
| Image quality | Passed |
| Cataract classification | No concern |
| Glaucoma classification | Uncertain, refer |
| Overall recommendation | Refer |
| Cataract calibrated score | 0.00000221 |
| Glaucoma calibrated score | 0.01431895 |
| Glaucoma threshold | 0.01473440 |
| Glaucoma uncertainty margin | 0.00120255 |
| Glaucoma distance from threshold | 0.00041545 |

The glaucoma prediction was classified as uncertain, while the
cataract prediction was classified as No concern.

The overall screening recommendation was Refer.

![Glaucoma uncertainty result](screenshots/glaucoma_uncertain.png)

*Figure 5. Glaucoma uncertainty screening result and glaucoma heatmap.*

### Condition-specific visualization

Both cataract and glaucoma heatmaps were inspected for
screening SCR-0031.

The application displayed the corresponding condition-specific
visualizations while preserving the original screening
classifications and overall recommendation.

![Cataract heatmap for SCR-0031](screenshots/glaucoma_uncertain_cataract_heatmap.png)

*Figure 6. Cataract heatmap for screening SCR-0031.*

### Detailed screening record

The detailed screening record displayed the image quality result,
calibrated predictions, classification thresholds, uncertainty
margin, distance from the threshold, and model identifier.

The displayed model version was:

`shared-resnet50-seed42-task12-onnx-v1`

![Glaucoma uncertainty detailed record](screenshots/glaucoma_uncertain_full_record.png)

*Figure 7. Detailed screening record for glaucoma uncertainty.*

### Test result

The observed cataract and glaucoma classifications and the overall
referral recommendation matched the expected results.

Screening completion, image quality assessment, condition-specific
visualization, and detailed record access were successful.

**TC-05 result: PASS**

## 7. Calibration and Referral Verification

The observed calibrated scores were compared with the corresponding
frozen classification thresholds and disease-specific uncertainty
margins.

Calculations below use the rounded values displayed in the
application. These values do not replace the full-precision
frozen calibration settings.

### Cataract uncertainty: SCR-0030

    p = 0.05442301
    t = 0.05983278
    m = 0.04416100

Absolute distance from the classification threshold:

    abs(p - t)
    = abs(0.05442301 - 0.05983278)
    = 0.00540977

Comparison with the uncertainty margin:

    0.00540977 <= 0.04416100

The calibrated cataract score falls within the frozen cataract
uncertainty margin.

Expected classification: Uncertain, refer.

Observed classification: Uncertain, refer.

**Verification: PASS**

### Glaucoma classification: SCR-0030

    p = 0.01017510
    t = 0.01473440
    m = 0.00120255

Approximate lower uncertainty boundary:

    t - m
    = 0.01473440 - 0.00120255
    = 0.01353185

Comparison:

    0.01017510 < 0.01353185

The calibrated glaucoma score is below the lower uncertainty
boundary.

Expected classification: No concern.

Observed classification: No concern.

**Verification: PASS**

### Glaucoma uncertainty: SCR-0031

    p = 0.01431895
    t = 0.01473440
    m = 0.00120255

Absolute distance from the classification threshold:

    abs(p - t)
    = abs(0.01431895 - 0.01473440)
    = 0.00041545

Comparison with the uncertainty margin:

    0.00041545 <= 0.00120255

The calibrated glaucoma score falls within the frozen glaucoma
uncertainty margin.

Expected classification: Uncertain, refer.

Observed classification: Uncertain, refer.

**Verification: PASS**

### Cataract classification: SCR-0031

    p = 0.00000221
    t = 0.05983278
    m = 0.04416100

Approximate lower uncertainty boundary:

    t - m
    = 0.05983278 - 0.04416100
    = 0.01567178

Comparison:

    0.00000221 < 0.01567178

The calibrated cataract score is below the lower uncertainty
boundary.

Expected classification: No concern.

Observed classification: No concern.

**Verification: PASS**

### Classification summary

| Screening ID | Disease | Calibrated score | Expected classification | Observed classification | Result |
|---|---|---:|---|---|---|
| SCR-0030 | Cataract | 0.05442301 | Uncertain, refer | Uncertain, refer | Pass |
| SCR-0030 | Glaucoma | 0.01017510 | No concern | No concern | Pass |
| SCR-0031 | Cataract | 0.00000221 | No concern | No concern | Pass |
| SCR-0031 | Glaucoma | 0.01431895 | Uncertain, refer | Uncertain, refer | Pass |

All four observed disease classifications are consistent with the
frozen decision rules at the available display precision.

### Overall referral recommendation

| Screening ID | Cataract | Glaucoma | Expected overall | Observed overall | Result |
|---|---|---|---|---|---|
| SCR-0030 | Uncertain, refer | No concern | Refer | Refer | Pass |
| SCR-0031 | No concern | Uncertain, refer | Refer | Refer | Pass |

Both cases demonstrate that uncertainty in either disease is
sufficient to trigger an overall referral recommendation.

### Image quality and prediction uncertainty

Both newly executed screenings passed the image quality assessment.

Their uncertainty classifications are consistent with the calibrated
scores falling within the corresponding disease-specific uncertainty
margins.

The uncertainty outcomes were therefore not caused by a failed
image quality assessment.

## 8. Grad-CAM Verification

Both disease-specific Grad-CAM visualizations were inspected for
the two newly executed screenings.

| Verification | SCR-0030 | SCR-0031 |
|---|---|---|
| Cataract heatmap displayed | Pass | Pass |
| Glaucoma heatmap displayed | Pass | Pass |
| Condition switching | Pass | Pass |
| Disease classifications preserved | Pass | Pass |
| Overall recommendation preserved | Pass | Pass |

The application displayed the corresponding condition-specific
visualizations when switching between cataract and glaucoma.

Switching between heatmaps did not change the displayed disease
classifications or overall referral recommendation.

This verification concerns application functionality and does not
establish clinical validity or anatomical accuracy of the
highlighted regions.

## 9. Screening History, Patient Review and PDF Export

### Screening history

The screening history displayed records representing all five
prediction scenarios.

| Screening ID | Cataract | Glaucoma | Overall |
|---|---|---|---|
| SCR-0031 | No concern | Uncertain, refer | Refer |
| SCR-0030 | Uncertain, refer | No concern | Refer |
| SCR-0028 | Refer | No concern | Refer |
| SCR-0026 | No concern | Refer | Refer |
| SCR-0025 | No concern | No concern | No concern |

SCR-0030 and SCR-0031 were created during the current testing
session.

The remaining records were already available in the application
history.

![Screening history](screenshots/screening_history.png)

*Figure 8. Screening history containing all five prediction scenarios.*

### Record retrieval

Screening SCR-0030 was reopened from the screening history.

The previously generated disease classifications, overall referral
recommendation, and screening information remained accessible.

![Reopened cataract uncertainty screening](screenshots/cataract_uncertain_reopened.png)

*Figure 9. Cataract uncertainty screening retrieved from history.*

### History verification

| Verification | Result |
|---|---|
| SCR-0030 available in history | Pass |
| SCR-0031 available in history | Pass |
| Disease classifications preserved | Pass |
| Overall recommendations preserved | Pass |
| Retrieval of SCR-0030 | Pass |
| Five prediction scenarios visible | Pass |

This verification demonstrates record availability and retrieval
through the application interface.

No direct database inspection or independent database-level
integrity testing was performed during this session.

### Patient page verification

The Patient page for demonstration patient P-003 was reviewed
using the two existing screening records.

| Verification | Result |
|---|---|
| Patient identifier | P-003 |
| Bilateral protocol status | Complete |
| Right-eye screening | SCR-0031 |
| Left-eye screening | SCR-0030 |
| Right-eye glaucoma classification | Uncertain, refer |
| Left-eye cataract classification | Uncertain, refer |
| Overall recommendation for both eyes | Refer |
| Corresponding heatmaps displayed | Pass |

![Patient P-003 bilateral screening review](screenshots/patient_p003.png)

*Figure 10. Patient page showing completed bilateral screening
and the corresponding disease-specific results.*

**Patient page verification: PASS.**

### Export summary PDF verification

The Export summary feature was tested using existing screening
SCR-0031.

The initial export attempt returned a Not signed in authentication
error. After signing out and signing in again, the PDF export
completed successfully. The underlying cause of the initial error
was not established.

The exported one-page PDF was inspected against the existing
screening record.

| Verification | Observed result |
|---|---|
| Patient identifier | P-003 |
| Screening identifier | SCR-0031 |
| Eye | Right (OD) |
| Image quality | Passed |
| Cataract classification | No concern |
| Glaucoma classification | Uncertain, refer |
| Overall recommendation | Refer |
| Cataract calibrated score | 0.000002 |
| Glaucoma calibrated score | 0.014319 |
| Model identifier | shared-resnet50-seed42-task12-onnx-v1 |
| Preprocessed fundus image | Present |
| Cataract heatmap | Present |
| Glaucoma heatmap | Present |
| Clinical-use disclaimer | Present |

The exported scores agree with the existing screening results
at the PDF's displayed precision.

![Exported screening summary PDF](screenshots/screening_summary_export.png)

*Figure 11. Successfully exported screening summary PDF for SCR-0031.*

**PDF export verification: PASS after reauthentication.**

No additional screening records were created for the Patient page
or PDF export verification.

## 10. Model and Evaluation Provenance

### Model identification

Both newly executed screening records displayed the following
model identifier:

`shared-resnet50-seed42-task12-onnx-v1`

The displayed thresholds were consistent with the frozen Task 12
configuration. Numerical disease-specific uncertainty margins
were verified against the frozen configuration rather than
treated as independently displayed application values.

The four live calibrated scores for SCR-0030 and SCR-0031
closely matched the corresponding frozen validation results.
Three scores matched to eight decimal places. The glaucoma
score for `872_right.jpg` differed by 0.00000001 at the reported
precision (frozen: 0.01431894; live: 0.01431895).
This difference did not affect the classification or referral
recommendation.

### Source commits

| Artifact or workflow | Source commit |
|---|---|
| Shared model training | 3836f00 |
| Internal evaluation | 43abb02 |
| Internal statistical analysis | b5cd34b |
| Internal results publication | a17df8c |
| External evaluation | cd35792 |
| ONNX integration evidence | b367fc2 |
| Repository baseline for this report | 5eeca64 |
| Backend used for SCR-0030 and SCR-0031 | b367fc2 |
| December 5 Cloud Run redeployment | 5eeca64 |

The source commits identify the existing training, evaluation,
and integration evidence.

They do not indicate that these workflows were rerun during
SCRUM-109.

### Post-redeployment verification

Following the December 5 redeployment, a separate verification
using validation image `477_right.jpg` (SCR-0032) confirmed that
the live scores matched the frozen results.

This verification was reported during integration review and is
not counted among the two newly executed uncertainty test cases.

The model and calibration settings were unchanged across the
two backend builds.

Deployment and validation confirmation:

- [Integration review confirmation](https://github.com/htmw/F2026-EyeQ/pull/125#issuecomment-7442935690)
- [Original backend commit](https://github.com/htmw/F2026-EyeQ/commit/b367fc2f25291ce3906891da0b63a49ef222ec39)
- [Redeployed backend commit](https://github.com/htmw/F2026-EyeQ/commit/5eeca6497b1c164bb2a122d7c65fb4dae03b4478)

### Original checkpoint

`checkpoints/task11/shared/shared_seed_42_best.pt`

### Checkpoint SHA-256

`9c4b9e7b4de308dd428af3f22a1eae0b5f3d857aa91464067c7e287b7dc910c7`

### ONNX SHA-256

`45b03285b61dda12eb02091dd1ae51c58012dd2e4305e4035d924976dc092d5e`

### Frozen calibration SHA-256

`d1d97e58e25d32892527db0ad459a7b9d555391e5abda924ff33f1700f14db71`

The calibration fingerprint uses LF-normalized file bytes.

These reference fingerprints originate from the existing
provenance evidence verified under SCRUM-108.

The model binaries were not independently downloaded or rehashed
during SCRUM-109.

### ONNX validation evidence

The existing ONNX validation report documents the comparison
between the original PyTorch model and the ONNX implementation
across 1,024 eyes.

| Validation metric | Cataract | Glaucoma |
|---|---:|---:|
| Classification agreement | 99.90% | 100% |
| Classification changes | 1 | 0 |
| Referral changes | 1 | 0 |
| Positive-case referral changes | 0 | 0 |

The existing validation report also records 744 matching and
280 differing preprocessed-image hashes.

The comparison does not establish exact numerical equivalence
between the PyTorch and ONNX implementations.

These results are referenced from the existing validation evidence
and were not recomputed during SCRUM-109.

### Related repository evidence

- [Real-model integration PR #120](https://github.com/htmw/F2026-EyeQ/pull/120)
- [ONNX integration PR #121](https://github.com/htmw/F2026-EyeQ/pull/121)
- [Evaluation integration PR #123](https://github.com/htmw/F2026-EyeQ/pull/123)
- [Evaluation integration documentation](../../evaluation/evaluation_integration.md)
- [ONNX model implementation](../../../backend/onnx_model.py)
- [ONNX validation report](../../onnx/validation-report.json)
- [Evaluation verification script](../../../scripts/verify_evaluation_integration.py)
- [Evaluation regression tests](../../../tests/test_evaluation_integration.py)

## 11. Verification Summary

### Application workflow verification

| Application view or interaction | Verification result |
|---|---|
| Authentication using existing demonstration account | Pass |
| Patient selection | Pass |
| Eye selection | Pass |
| Fundus image upload | Pass |
| Cataract test image preview | Pass |
| Screening completion | Pass |
| Image quality assessment | Pass |
| Cataract uncertainty classification | Pass |
| Glaucoma uncertainty classification | Pass |
| Non-target disease classifications | Pass |
| Overall referral recommendation | Pass |
| Cataract Grad-CAM visualization | Pass |
| Glaucoma Grad-CAM visualization | Pass |
| Condition-specific heatmap switching | Pass |
| Detailed screening record | Pass |
| Displayed model identification | Pass |
| Screening history | Pass |
| Retrieval of SCR-0030 | Pass |
| Patient page and bilateral screening review | Pass |
| PDF summary export | Pass after reauthentication |

### Five-screen coverage

Application screen coverage is distinct from the five prediction
scenarios documented in Section 4.

| Application screen | Supporting evidence | Result |
|---|---|---|
| Upload | Figure 1 | Pass |
| Results | Figures 2, 3, 5 and 6 | Pass |
| Record | Figures 4 and 7 | Pass |
| History | Figures 8 and 9 | Pass |
| Patient | Figure 10 | Pass |

The additional PDF export functionality is documented in Figure 11.

### Test execution summary

| Metric | Result |
|---|---|
| Total prediction scenarios covered | 5 |
| Previously reported successful scenarios | 3 |
| Newly executed test cases | 2 |
| Newly executed test cases passed | 2 |
| Newly executed test cases failed | 0 |
| Observed disease classifications verified | 4/4 |
| Overall referral recommendations verified | 2/2 |
| Unresolved blocking application issues | None within tested scope |
| PDF export authentication error | Successful retry after reauthentication |
| Application screens covered | 5/5 |
| PDF summary export | Pass after reauthentication |
| Supporting screenshots | 11 |
| Application source code changes | None |
| Model or calibration changes | None |
| Research evaluation reruns | None |

### Documentation reference verification

The report contains eleven unique screenshot references and five
unique local repository file references.

All sixteen local references were checked for file existence.

| Reference category | Checked | Passed | Failed |
|---|---:|---:|---:|
| Screenshot files | 11 | 11 | 0 |
| Related repository files | 5 | 5 | 0 |
| Total | 16 | 16 | 0 |

The reference verification confirms local file availability.
It does not independently validate external URLs or establish
clinical accuracy.

**Manual uncertainty testing result: PASS (2/2).**

## 12. Scope and Limitations

- Testing was performed through the deployed application interface.
- Two uncertainty scenarios were newly executed.
- Three additional prediction scenarios were previously reported
  as successful, and corresponding outcomes were observed in
  the existing screening history.
- The first three scenarios were not independently rerun during
  the current session.
- Original ODIR-5K validation images were used to exercise application
  behavior rather than establish independent generalization
  performance.
- Two demonstration screening records were created through the
  normal application workflow.
- Repeating the screening procedure may create additional records
  in the shared demonstration environment.
- Screening history and record retrieval were verified through
  the application interface.
- Direct database integrity testing was not performed.
- Model fingerprints and ONNX comparison results are referenced
  from existing provenance evidence.
- Backend deployment commits were confirmed during integration
  review. The exact deployed frontend commit was not independently
  established.
- No model training or research evaluations were rerun.
- No application source code, model weights, calibration settings,
  or database configuration was modified.
- No new automated regression tests were introduced as part of
  this manual testing task.
- All five required application screens were exercised within the
  documented workflow. Exhaustive testing of every interaction
  on those screens is not claimed.
- PDF export succeeded after reauthentication. The cause of the
  initial authentication error remains unconfirmed.
- Clinical accuracy, diagnostic performance, and Grad-CAM
  localization validity are outside the scope of this testing.

DUAL is a research prototype. Its screening results and
visualizations are not intended to replace professional
clinical diagnosis.

## 13. Conclusion

The deployed DUAL application successfully processed both selected
fundus images using the integrated real-model screening workflow.

The cataract and glaucoma uncertainty scenarios produced the
expected disease-specific Uncertain, refer classifications and
overall referral recommendations.

All four observed disease classifications were consistent with
the frozen classification thresholds and disease-specific
uncertainty margins at the available display precision.

Both images passed the image quality assessment.

Condition-specific Grad-CAM visualization, heatmap switching,
detailed screening records, screening history, and retrieval
of a completed screening behaved as expected within the
tested scope.

The displayed model identifier and calibration settings were
consistent with the previously verified ONNX integration and
frozen evaluation configuration.

Both newly executed uncertainty test cases passed. All five required
application screens were covered, and PDF summary export succeeded
after reauthentication.

All four live calibrated scores closely matched the frozen
validation results, with three matching to eight decimal places
and one differing by 0.00000001 at the reported precision.
All classification and referral decisions remained consistent
with the frozen decision rules. No unresolved blocking issues
remained within the tested scope.

The report and supporting screenshots provide a traceable record
of the application testing completed under SCRUM-109.

Final repository tagging is addressed separately under SCRUM-110.