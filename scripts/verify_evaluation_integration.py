
"""SCRUM-108: Read-only evaluation integration verification.

Connect approved training metadata, frozen calibration, existing
evaluation artifacts, and optional application model metadata.

This script does not run inference, train models, recompute metrics,
modify evaluation artifacts, or connect to the production database.
"""

import argparse
import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.real_model.calibration import load_frozen_settings
from backend.real_model.metadata import load_model_metadata


INTERNAL_DIR = ROOT / "results/task13/internal_test"
EXTERNAL_DIR = ROOT / "results/external/frozen_run_20261030"

INTERNAL_EXECUTION_COMMIT = (
    "43abb029396acec4a96184d1e986587c632af6f5"
)

INTERNAL_ANALYSIS_COMMIT = (
    "b5cd34bb84bf7d83bf7d14972a3e9c6b5dc739ef"
)

EXTERNAL_EXECUTION_COMMIT = (
    "cd357921e6e47a3982751adf42a2afe009330f8c"
)

EXPECTED_SETTINGS_SHA256 = (
    "d1d97e58e25d32892527db0ad459a7b9d"
    "555391e5abda924ff33f1700f14db71"
)

ONNX_VERSION = "shared-resnet50-seed42-task12-onnx-v1"

ONNX_SHA256 = (
    "45b03285b61dda12eb02091dd1ae51c580"
    "12dd2e4305e4035d924976dc092d5e"
)

CONDITIONS = ("cataract", "glaucoma")

INTERNAL_ANALYSIS_DIR = ROOT / "results/task13/internal_auc_ci"
INTERNAL_ANALYSIS_RESULTS_COMMIT = "a17df8c"


def require(condition, message):
    """Raise an explicit verification error."""
    if not condition:
        raise ValueError(message)


def read_json(path):
    """Read an existing JSON artifact."""
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def sha256_file(path):
    """Calculate SHA-256 without modifying the file."""
    digest = hashlib.sha256()

    with path.open("rb") as handle:
        for chunk in iter(
            lambda: handle.read(1024 * 1024), b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


def verify_artifact(directory, filename, expected_hash):
    """Verify an existing evaluation artifact."""
    require(
        Path(filename).name == filename,
        f"Invalid artifact filename: {filename}",
    )

    path = directory / filename

    require(
        path.is_file(),
        f"Missing artifact: {path}",
    )

    require(
        sha256_file(path) == expected_hash,
        f"Artifact SHA-256 mismatch: {filename}",
    )


def verify_source_commit(commit, path):
    """Compare current source bytes with the execution commit."""
    result = subprocess.run(
        ["git", "show", f"{commit}:{path}"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    )

    current = (ROOT / path).read_bytes()

    require(
        current.replace(b"\r\n", b"\n")
        == result.stdout.replace(b"\r\n", b"\n"),
        f"Source differs from execution commit: {path}",
    )


def verify_internal(metadata):
    """Verify the completed internal evaluation evidence."""
    manifest = read_json(
        INTERNAL_DIR / "run_manifest.json"
    )

    require(
        manifest["status"] == "completed",
        "Internal evaluation is not marked completed",
    )

    require(
        manifest["settings_sha256"]
        == metadata["calibration_file_sha256"],
        "Internal calibration fingerprint mismatch",
    )

    require(
        manifest["checkpoints"][metadata["checkpoint"]]
        == metadata["checkpoint_sha256"],
        "Internal checkpoint fingerprint mismatch",
    )

    require(
        manifest["test_eyes"] == 1036
        and manifest["test_patients"] == 522,
        "Unexpected internal test population",
    )

    expected_files = {
        f"{kind}_{condition}_seed_{seed}_test.csv"
        for kind in ("single", "shared")
        for condition in CONDITIONS
        for seed in (42, 43, 44)
    }

    outputs = manifest["outputs"]

    require(
        len(outputs) == len(expected_files)
        and {row["filename"] for row in outputs}
        == expected_files,
        "Unexpected internal prediction artifact set",
    )

    for row in outputs:
        require(
            row["rows"] == 1036,
            f"Unexpected row count: {row['filename']}",
        )

        verify_artifact(
            INTERNAL_DIR,
            row["filename"],
            row["sha256"],
        )

    verify_source_commit(
        INTERNAL_EXECUTION_COMMIT,
        "scripts/evaluate_internal_test.py",
    )

    verify_source_commit(
        INTERNAL_ANALYSIS_COMMIT,
        "scripts/compute_internal_auc_ci.py",
    )

    return manifest


def verify_internal_analysis(metadata, internal):
    """Verify existing statistical analysis provenance and results."""
    manifest = read_json(
        INTERNAL_ANALYSIS_DIR / "analysis_manifest.json"
    )

    require(
        manifest["status"] == "completed",
        "Internal statistical analysis is not completed",
    )

    require(
        manifest["source_manifest_sha256"]
        == sha256_file(INTERNAL_DIR / "run_manifest.json"),
        "Internal analysis source manifest mismatch",
    )

    require(
        manifest["source_csv_sha256"]
        == {
            row["filename"]: row["sha256"]
            for row in internal["outputs"]
        },
        "Internal analysis prediction fingerprints mismatch",
    )

    require(
        manifest["source_settings_sha256"]
        == metadata["calibration_file_sha256"],
        "Internal analysis calibration fingerprint mismatch",
    )

    require(
        manifest["test_eyes"] == 1036
        and manifest["test_patients"] == 522
        and manifest["bootstrap_replicates"] == 2000
        and manifest["bootstrap_random_seed"] == 42
        and manifest["per_seed_rows"] == 12
        and manifest["summary_rows"] == 4,
        "Unexpected internal statistical analysis configuration",
    )

    for filename in (
        "analysis_manifest.json",
        "per_seed_auc_ci.csv",
        "seed_summary.csv",
    ):
        verify_source_commit(
            INTERNAL_ANALYSIS_RESULTS_COMMIT,
            f"results/task13/internal_auc_ci/{filename}",
        )

    return manifest


def verify_external(metadata, internal):
    """Verify the completed external evaluation evidence."""
    manifest = read_json(
        EXTERNAL_DIR / "run_manifest.json"
    )

    require(
        manifest["status"] == "complete",
        "External evaluation is not marked complete",
    )

    require(
        manifest["commit"] == EXTERNAL_EXECUTION_COMMIT,
        "Unexpected external execution commit",
    )

    require(
        manifest["settings_sha256"]
        == metadata["calibration_file_sha256"],
        "External calibration fingerprint mismatch",
    )

    require(
        manifest["checkpoint_sha256"]
        == internal["checkpoints"],
        "Internal and external checkpoint sets disagree",
    )

    expected_files = {
        "predictions.csv",
        "metrics.csv",
        "calibration_bins.csv",
        "external_results.md",
    }

    artifacts = manifest["artifact_sha256"]

    require(
        set(artifacts) == expected_files,
        "Unexpected external artifact set",
    )

    for filename, expected_hash in artifacts.items():
        verify_artifact(
            EXTERNAL_DIR,
            filename,
            expected_hash,
        )

    require(
        manifest["predictions_sha256"]
        == artifacts["predictions.csv"],
        "External prediction fingerprints disagree",
    )

    for path in (
        "scripts/evaluate_external.py",
        "scripts/external_metrics.py",
    ):
        verify_source_commit(
            EXTERNAL_EXECUTION_COMMIT,
            path,
        )

    return manifest



def verify_onnx_evidence(metadata, ref=None):
    """Verify existing ONNX evidence without executing the runtime."""
    def read_evidence(path):
        if ref is None:
            return (ROOT / path).read_bytes()
        return subprocess.run(
            ["git", "show", f"{ref}:{path}"],
            cwd=ROOT,
            capture_output=True,
            check=True,
        ).stdout

    tree = ast.parse(
        read_evidence("backend/onnx_model.py").decode("utf-8")
    )

    constants = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in (
                    "VERSION", "MODEL_SHA256", "SETTINGS_SHA256"
                ):
                    constants[target.id] = ast.literal_eval(node.value)

    require(
        constants.get("VERSION") == ONNX_VERSION,
        "ONNX source version mismatch",
    )
    require(
        constants.get("MODEL_SHA256") == ONNX_SHA256,
        "ONNX source model fingerprint mismatch",
    )
    require(
        constants.get("SETTINGS_SHA256")
        == metadata["calibration_file_sha256"],
        "ONNX source calibration fingerprint mismatch",
    )

    settings = read_evidence(
        "backend/model_artifacts/frozen_settings.json"
    )
    digest = hashlib.sha256(
        settings.replace(b"\\r\\n", b"\\n")
    ).hexdigest()

    require(
        digest == metadata["calibration_file_sha256"],
        "ONNX frozen calibration file mismatch",
    )

    report = json.loads(
        read_evidence("documents/onnx/validation-report.json")
    )

    require(
        report["images"] == 1024,
        "Unexpected ONNX validation population",
    )
    require(
        report["preprocessed_hashes"] == {
            "matched": 744,
            "different": 280,
            "unavailable": 0,
        },
        "Unexpected ONNX preprocessing comparison",
    )

    for condition, expected_changes in (
        ("cataract", 1), ("glaucoma", 0)
    ):
        result = report["conditions"][condition]
        require(
            result["classification_changes"] == expected_changes
            and result["referral_changes"] == expected_changes
            and result["positive_classification_changes"] == 0
            and result["positive_referral_changes"] == 0,
            f"Unexpected ONNX validation results: {condition}",
        )

    changes = report["classification_changes"]
    require(
        len(changes) == 1
        and changes[0]["filename"] == "987_left.jpg"
        and changes[0]["condition"] == "cataract"
        and changes[0]["label"] == 0
        and changes[0]["frozen_result"] == "uncertain"
        and changes[0]["onnx_result"] == "no_concern",
        "Unexpected ONNX classification discrepancy",
    )

    return report


def verify_application(application, metadata):
    """Compare supplied ONNX metadata with approved provenance."""
    require(
        application["id"] == ONNX_VERSION,
        "Unexpected application model version",
    )

    require(
        application["is_mock"] is False,
        "Application is using a mock model",
    )

    provenance = application["provenance"]

    require(
        isinstance(provenance, dict),
        "Application provenance must be a JSON object",
    )

    expected = {
        "runtime": "onnxruntime",
        "onnx_sha256": ONNX_SHA256,
        "checkpoint": metadata["checkpoint"],
        "checkpoint_sha256": metadata["checkpoint_sha256"],
        "seed": metadata["seed"],
        "calibration_method": metadata["calibration_method"],
        "calibration_sha256": metadata[
            "calibration_file_sha256"
        ],
        "calibration_hash_representation": metadata[
            "calibration_hash_representation"
        ],
        "platt_coefficients": metadata["platt_coefficients"],
    }

    for field, value in expected.items():
        require(
            provenance.get(field) == value,
            f"Application provenance mismatch: {field}",
        )

    for field in ("thresholds", "uncertain_margins"):
        require(
            application[field] == metadata[field],
            f"Application calibration mismatch: {field}",
        )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--application-metadata",
        type=Path,
        help="Existing JSON response from the application's model endpoint",
    )

    parser.add_argument(
        "--onnx-ref",
        help=(
            "Optional Git ref containing ONNX evidence "
            "before integration into the working branch"
        ),
    )

    args = parser.parse_args()

    try:
        deployment, settings = load_frozen_settings()

        metadata = load_model_metadata(
            deployment,
            settings,
        )

        require(
            metadata["calibration_file_sha256"]
            == EXPECTED_SETTINGS_SHA256,
            "Approved calibration fingerprint mismatch",
        )

        print("[PASS] Training and calibration provenance")

        internal = verify_internal(metadata)

        print("[PASS] Internal evaluation: 12 artifacts")
        print(
            f"       Execution commit: "
            f"{INTERNAL_EXECUTION_COMMIT}"
        )
        print(
            f"       Analysis commit: "
            f"{INTERNAL_ANALYSIS_COMMIT}"
        )

        verify_internal_analysis(metadata, internal)

        print("[PASS] Internal statistical analysis: 3 artifacts")
        print(
            f"       Results publication commit: "
            f"{INTERNAL_ANALYSIS_RESULTS_COMMIT}"
        )

        verify_external(metadata, internal)

        print("[PASS] External evaluation: 4 artifacts")
        print(
            f"       Execution commit: "
            f"{EXTERNAL_EXECUTION_COMMIT}"
        )

        report = verify_onnx_evidence(
            metadata,
            ref=args.onnx_ref,
        )

        print("[PASS] ONNX source and calibration provenance")
        print("[PASS] Existing ONNX validation report")
        print(f"       Validation eyes: {report['images']}")
        print(f"       Evidence source: {args.onnx_ref or 'working tree'}")
        print("       Cataract classification agreement: 99.90%")
        print("       Glaucoma classification agreement: 100%")
        print("       Disease-positive referral changes: 0")
        print("       Preprocessing hashes matched: 744/1024")
        print("       One negative cataract case changed classification")
        print("       No numerical equivalence claim is made")

        if args.application_metadata is not None:
            application = read_json(
                args.application_metadata
            )

            verify_application(
                application,
                metadata,
            )

            print("[PASS] Application metadata compatibility")
            print(
                "[NOTE] Metadata agreement does not establish "
                "numerical equivalence of ONNX predictions."
            )
        else:
            print(
                "[PENDING] Application metadata not supplied"
            )

        print("\nTraining commit:")
        print(metadata["training_commit"])

        print("\nCheckpoint SHA-256:")
        print(metadata["checkpoint_sha256"])

        print("\nCalibration SHA-256:")
        print(metadata["calibration_file_sha256"])

        print(
            "\nNo training, inference or evaluation rerun "
            "was performed."
        )

        if args.application_metadata is None:
            print(
                "RESULT: Evaluation evidence verified; "
                "application comparison pending."
            )
        else:
            print(
                "RESULT: Evaluation evidence and supplied "
                "application metadata verified."
            )

        return 0

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.CalledProcessError,
    ) as error:
        print(
            f"[FAIL] {error}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
