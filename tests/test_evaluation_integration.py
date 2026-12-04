
"""Regression tests for SCRUM-108 evaluation integration."""

import copy
import hashlib
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import verify_evaluation_integration as verifier


@pytest.fixture
def approved_metadata():
    """Load approved training and frozen calibration metadata."""
    deployment, settings = verifier.load_frozen_settings()

    return verifier.load_model_metadata(
        deployment,
        settings,
    )


@pytest.fixture
def application_metadata(approved_metadata):
    """Construct synthetic application metadata for regression tests."""
    metadata = approved_metadata

    return {
        "id": verifier.ONNX_VERSION,
        "is_mock": False,
        "thresholds": copy.deepcopy(
            metadata["thresholds"]
        ),
        "uncertain_margins": copy.deepcopy(
            metadata["uncertain_margins"]
        ),
        "provenance": {
            "runtime": "onnxruntime",
            "onnx_sha256": verifier.ONNX_SHA256,
            "checkpoint": metadata["checkpoint"],
            "checkpoint_sha256": metadata[
                "checkpoint_sha256"
            ],
            "seed": metadata["seed"],
            "calibration_method": metadata[
                "calibration_method"
            ],
            "calibration_sha256": metadata[
                "calibration_file_sha256"
            ],
            "calibration_hash_representation": metadata[
                "calibration_hash_representation"
            ],
            "platt_coefficients": copy.deepcopy(
                metadata["platt_coefficients"]
            ),
        },
    }


def test_approved_calibration_fingerprint(
    approved_metadata,
):
    assert (
        approved_metadata["calibration_file_sha256"]
        == verifier.EXPECTED_SETTINGS_SHA256
    )


def test_valid_application_metadata(
    application_metadata,
    approved_metadata,
):
    verifier.verify_application(
        application_metadata,
        approved_metadata,
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("id", "v0-mock"),
        ("is_mock", True),
    ],
)
def test_invalid_application_identity(
    application_metadata,
    approved_metadata,
    field,
    value,
):
    application_metadata[field] = value

    with pytest.raises(ValueError):
        verifier.verify_application(
            application_metadata,
            approved_metadata,
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("runtime", "incorrect-runtime"),
        ("onnx_sha256", "0" * 64),
        ("checkpoint_sha256", "0" * 64),
        ("checkpoint", "incorrect_checkpoint.pt"),
        ("seed", 43),
        ("calibration_method", "incorrect-method"),
        ("calibration_sha256", "0" * 64),
        ("calibration_hash_representation", "incorrect"),
    ],
)
def test_invalid_application_provenance(
    application_metadata,
    approved_metadata,
    field,
    value,
):
    application_metadata["provenance"][field] = value

    with pytest.raises(
        ValueError,
        match=field,
    ):
        verifier.verify_application(
            application_metadata,
            approved_metadata,
        )


@pytest.mark.parametrize(
    "condition",
    ["cataract", "glaucoma"],
)
@pytest.mark.parametrize(
    "field",
    ["thresholds", "uncertain_margins"],
)
def test_invalid_condition_calibration(
    application_metadata,
    approved_metadata,
    condition,
    field,
):
    application_metadata[field][condition] += 0.01

    with pytest.raises(
        ValueError,
        match=field,
    ):
        verifier.verify_application(
            application_metadata,
            approved_metadata,
        )


@pytest.mark.parametrize(
    "condition",
    ["cataract", "glaucoma"],
)
@pytest.mark.parametrize(
    "coefficient",
    ["scale", "offset"],
)
def test_invalid_platt_coefficients(
    application_metadata,
    approved_metadata,
    condition,
    coefficient,
):
    application_metadata["provenance"][
        "platt_coefficients"
    ][condition][coefficient] += 0.01

    with pytest.raises(
        ValueError,
        match="platt_coefficients",
    ):
        verifier.verify_application(
            application_metadata,
            approved_metadata,
        )


def test_missing_provenance_field(
    application_metadata,
    approved_metadata,
):
    del application_metadata["provenance"][
        "checkpoint_sha256"
    ]

    with pytest.raises(
        ValueError,
        match="checkpoint_sha256",
    ):
        verifier.verify_application(
            application_metadata,
            approved_metadata,
        )


def test_valid_artifact(tmp_path):
    content = b"synthetic evaluation artifact\n"
    artifact = tmp_path / "predictions.csv"
    artifact.write_bytes(content)

    expected_hash = hashlib.sha256(
        content
    ).hexdigest()

    verifier.verify_artifact(
        tmp_path,
        artifact.name,
        expected_hash,
    )


def test_corrupted_artifact(tmp_path):
    original = b"original synthetic artifact\n"
    artifact = tmp_path / "predictions.csv"

    expected_hash = hashlib.sha256(
        original
    ).hexdigest()

    artifact.write_bytes(
        b"modified synthetic artifact\n"
    )

    with pytest.raises(
        ValueError,
        match="SHA-256 mismatch",
    ):
        verifier.verify_artifact(
            tmp_path,
            artifact.name,
            expected_hash,
        )


def test_missing_artifact(tmp_path):
    with pytest.raises(
        ValueError,
        match="Missing artifact",
    ):
        verifier.verify_artifact(
            tmp_path,
            "missing.csv",
            "0" * 64,
        )


def test_invalid_artifact_path(tmp_path):
    with pytest.raises(
        ValueError,
        match="Invalid artifact filename",
    ):
        verifier.verify_artifact(
            tmp_path,
            "../predictions.csv",
            "0" * 64,
        )


def test_internal_evaluation_evidence(
    approved_metadata,
):
    manifest = verifier.verify_internal(
        approved_metadata
    )

    assert manifest["status"] == "completed"
    assert len(manifest["outputs"]) == 12


def test_external_evaluation_evidence(
    approved_metadata,
):
    internal = verifier.verify_internal(
        approved_metadata
    )

    external = verifier.verify_external(
        approved_metadata,
        internal,
    )

    assert external["status"] == "complete"
    assert len(external["artifact_sha256"]) == 4

    assert (
        external["commit"]
        == verifier.EXTERNAL_EXECUTION_COMMIT
    )


@pytest.mark.parametrize(
    "invalid_provenance",
    [None, [], "invalid", 123],
)
def test_malformed_application_provenance(
    application_metadata,
    approved_metadata,
    invalid_provenance,
):
    application_metadata["provenance"] = invalid_provenance

    with pytest.raises(
        ValueError,
        match="Application provenance must be a JSON object",
    ):
        verifier.verify_application(
            application_metadata,
            approved_metadata,
        )


def test_internal_statistical_analysis_evidence(
    approved_metadata,
):
    internal = verifier.verify_internal(
        approved_metadata
    )

    analysis = verifier.verify_internal_analysis(
        approved_metadata,
        internal,
    )

    assert analysis["status"] == "completed"
    assert analysis["bootstrap_replicates"] == 2000
    assert analysis["per_seed_rows"] == 12
    assert analysis["summary_rows"] == 4



ONNX_EVIDENCE_REF = "b367fc2"


def test_onnx_evidence(approved_metadata):
    report = verifier.verify_onnx_evidence(
        approved_metadata,
        ref=ONNX_EVIDENCE_REF,
    )
    assert report["images"] == 1024


def test_onnx_cataract_discrepancy(approved_metadata):
    report = verifier.verify_onnx_evidence(
        approved_metadata,
        ref=ONNX_EVIDENCE_REF,
    )
    assert report["conditions"]["cataract"]["classification_changes"] == 1
    assert report["conditions"]["cataract"]["positive_referral_changes"] == 0


def test_onnx_glaucoma_agreement(approved_metadata):
    report = verifier.verify_onnx_evidence(
        approved_metadata,
        ref=ONNX_EVIDENCE_REF,
    )
    assert report["conditions"]["glaucoma"]["classification_changes"] == 0
    assert report["conditions"]["glaucoma"]["referral_changes"] == 0


def test_onnx_calibration_mismatch(approved_metadata):
    metadata = dict(approved_metadata)
    metadata["calibration_file_sha256"] = "0" * 64

    with pytest.raises(ValueError, match="ONNX source calibration"):
        verifier.verify_onnx_evidence(
            metadata,
            ref=ONNX_EVIDENCE_REF,
        )


def test_onnx_model_hash_mismatch(approved_metadata, monkeypatch):
    monkeypatch.setattr(verifier, "ONNX_SHA256", "0" * 64)

    with pytest.raises(ValueError, match="ONNX source model fingerprint"):
        verifier.verify_onnx_evidence(
            approved_metadata,
            ref=ONNX_EVIDENCE_REF,
        )


@pytest.mark.parametrize("newline", [b"\n", b"\r\n"])
def test_onnx_calibration_line_endings(
    approved_metadata, monkeypatch, tmp_path, newline
):
    import subprocess

    paths = [
        "backend/onnx_model.py",
        "backend/model_artifacts/frozen_settings.json",
        "documents/onnx/validation-report.json",
    ]

    for relative_path in paths:
        content = subprocess.check_output(
            ["git", "show", f"{ONNX_EVIDENCE_REF}:{relative_path}"],
            cwd=ROOT,
        )

        if relative_path.endswith("frozen_settings.json"):
            content = content.replace(b"\r\n", b"\n")
            content = content.replace(b"\n", newline)

        destination = tmp_path / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)

    monkeypatch.setattr(verifier, "ROOT", tmp_path)

    report = verifier.verify_onnx_evidence(approved_metadata)
    assert report["images"] == 1024


def test_original_crlf_artifact_preserved(tmp_path):
    content = b"image,score\r\nsample.jpg,0.5\r\n"
    artifact = tmp_path / "predictions.csv"
    artifact.write_bytes(content)

    verifier.verify_artifact(
        tmp_path,
        artifact.name,
        hashlib.sha256(content).hexdigest(),
    )


def test_artifact_line_ending_conversion_rejected(tmp_path):
    original = b"image,score\r\nsample.jpg,0.5\r\n"
    artifact = tmp_path / "predictions.csv"
    artifact.write_bytes(original.replace(b"\r\n", b"\n"))

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        verifier.verify_artifact(
            tmp_path,
            artifact.name,
            hashlib.sha256(original).hexdigest(),
        )
