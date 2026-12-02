"""Regression tests for frozen Task 12 calibration in SCRUM-107."""

import csv
import json
import sys
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.real_model import calibration


VALIDATION_PATH = (
    PROJECT_ROOT
    / "results/calibration/shared/shared_seed_42_validation.csv"
)


@pytest.mark.parametrize(
    "condition, expected_positive, expected_found, "
    "expected_referred, expected_uncertain",
    [
        ("cataract", 46, 45, 129, 52),
        ("glaucoma", 39, 38, 377, 52),
    ],
)
def test_frozen_validation_counts(
    condition,
    expected_positive,
    expected_found,
    expected_referred,
    expected_uncertain,
):
    """Committed validation scores reproduce frozen Task 12 counts."""
    _, selected = calibration.load_frozen_settings()
    settings = selected[condition]

    with VALIDATION_PATH.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 1024

    positive = 0
    found = 0
    referred = 0
    uncertain = 0

    for row in rows:
        label = int(row[condition])
        raw_logit = float(row[f"{condition}_logit"])

        probability = calibration.calibrate_logit(raw_logit, settings)
        classification = calibration.classify_probability(
            probability, settings
        )

        needs_referral = calibration.requires_referral(classification)

        positive += int(label == 1)
        found += int(label == 1 and needs_referral)
        referred += int(needs_referral)
        uncertain += int(classification == "uncertain")

    assert positive == expected_positive
    assert found == expected_found
    assert referred == expected_referred
    assert uncertain == expected_uncertain


@pytest.mark.parametrize(
    "status, frozen",
    [
        ("frozen", False),
        ("draft", True),
    ],
)
def test_mismatched_frozen_flags_are_rejected(
    tmp_path, monkeypatch, status, frozen
):
    """Both frozen indicators must be valid."""
    document = json.loads(
        calibration.SETTINGS_PATH.read_text(encoding="utf-8")
    )

    document["status"] = status
    document["frozen"] = frozen

    temporary_settings = tmp_path / "frozen_settings.json"
    temporary_settings.write_text(
        json.dumps(document), encoding="utf-8"
    )

    monkeypatch.setattr(
        calibration, "SETTINGS_PATH", temporary_settings
    )

    with pytest.raises(
        ValueError, match="Calibration settings are not frozen"
    ):
        calibration.load_frozen_settings()


@pytest.mark.parametrize("condition", ["cataract", "glaucoma"])
def test_uncertainty_margin_above_one_is_rejected(
    tmp_path, monkeypatch, condition
):
    """Reject an uncertainty margin outside the valid upper bound."""
    document = json.loads(
        calibration.SETTINGS_PATH.read_text(encoding="utf-8")
    )

    for row in document["runs"]:
        if (
            row["model_kind"] == "shared"
            and row["seed"] == 42
            and row["disease"] == condition
        ):
            row["uncertain_margin"] = 1.01

    temporary_settings = tmp_path / "frozen_settings.json"
    temporary_settings.write_text(
        json.dumps(document), encoding="utf-8"
    )

    monkeypatch.setattr(
        calibration, "SETTINGS_PATH", temporary_settings
    )

    with pytest.raises(
        ValueError, match="Invalid uncertainty margin"
    ):
        calibration.load_frozen_settings()


@pytest.mark.parametrize("condition", ["cataract", "glaucoma"])
def test_classification_boundaries(condition):
    """Verify classification around disease-specific boundaries."""
    _, selected = calibration.load_frozen_settings()
    settings = selected[condition]

    threshold = settings["threshold"]
    margin = settings["uncertain_margin"]

    lower = threshold - margin
    upper = threshold + margin
    epsilon = 1e-8

    cases = [
        (lower - epsilon, "no_concern"),
        (lower + epsilon, "uncertain"),
        (threshold, "uncertain"),
        (upper - epsilon, "uncertain"),
        (upper + epsilon, "refer"),
    ]

    for probability, expected in cases:
        assert calibration.classify_probability(
            probability, settings
        ) == expected


def test_glaucoma_classification_preserves_precision():
    """Verify Ansh's premature rounding example."""
    _, selected = calibration.load_frozen_settings()
    settings = selected["glaucoma"]

    probability = 0.01351

    assert calibration.classify_probability(
        probability, settings
    ) == "no_concern"

    assert calibration.classify_probability(
        round(probability, 3), settings
    ) == "uncertain"