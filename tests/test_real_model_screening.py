"""Regression tests for real-model screening in SCRUM-107."""

import hashlib
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.real_model.calibration import load_frozen_settings


CONDITIONS = ("cataract", "glaucoma")

SAMPLE_IMAGE = (
    PROJECT_ROOT / "Preprocessed/ODIR/261_left.jpg"
)

SECOND_SAMPLE_IMAGE = (
    PROJECT_ROOT / "Preprocessed/ODIR/2342_left.jpg"
)

EXPECTED_CALIBRATION_SHA256 = (
    "d1d97e58e25d32892527db0ad459a7b9d"
    "555391e5abda924ff33f1700f14db71"
)

EXPECTED_CHECKPOINT_SHA256 = (
    "9c4b9e7b4de308dd428af3f22a1eae0b5f"
    "3d857aa91464067c7e287b7dc910c7"
)

EXPECTED_TRAINING_COMMIT = (
    "3836f00f11d9ce1189c349a39591eaa0753795de"
)


@pytest.fixture(scope="module")
def screener():
    """Load the approved model once for the screening tests."""

    deployment, _ = load_frozen_settings()
    checkpoint_path = PROJECT_ROOT / deployment["checkpoint"]

    if not checkpoint_path.is_file():
        pytest.skip("Approved seed-42 checkpoint is missing")

    from backend.real_model.interface import RealScreeningInterface

    with RealScreeningInterface() as interface:
        yield interface


@pytest.mark.parametrize(
    "values",
    [
        [],
        [0.0, 0.0],
        [-2.0, -1.0],
        [1.0, 1.0],
        [0.0, float("nan")],
        [0.0, float("inf")],
        [0.0, float("-inf")],
    ],
    ids=[
        "empty",
        "zero",
        "negative",
        "constant",
        "nan",
        "positive-infinity",
        "negative-infinity",
    ],
)
def test_invalid_activation_maps(values):
    """Invalid activation maps must not produce misleading overlays."""

    import numpy as np

    from backend.real_model.gradcam import RealGradCAM

    cam = np.asarray(values, dtype=np.float32)

    normalized, status = RealGradCAM.normalize_cam(cam)

    assert normalized is None
    assert status == "No positive activation"


def test_valid_activation_map():
    """A valid positive activation map must normalize correctly."""

    import numpy as np

    from backend.real_model.gradcam import RealGradCAM

    cam = np.array(
        [[0.0, 1.0], [2.0, 4.0]],
        dtype=np.float32,
    )

    normalized, status = RealGradCAM.normalize_cam(cam)

    assert status == "Valid"
    assert normalized is not None
    assert np.isfinite(normalized).all()
    assert float(normalized.min()) == 0.0
    assert float(normalized.max()) == 1.0


def test_blank_black_image_has_no_glaucoma_overlay(screener):
    """Preserve predictions when glaucoma has no positive activation."""

    import numpy as np

    image = np.zeros(
        (512, 512, 3),
        dtype=np.uint8,
    )

    result = screener.screen(image)

    assert set(result["predictions"]) == set(CONDITIONS)
    assert set(result["heatmaps"]) == set(CONDITIONS)

    for condition in CONDITIONS:
        prediction = result["predictions"][condition]

        assert math.isfinite(prediction["raw_logit"])
        assert 0.0 <= prediction["probability"] <= 1.0
        assert prediction["classification"] in (
            "no_concern",
            "uncertain",
            "refer",
        )

    glaucoma_heatmap = result["heatmaps"]["glaucoma"]

    assert glaucoma_heatmap["status"] == "No positive activation"
    assert glaucoma_heatmap["overlay"] is None


def test_both_predictions_and_heatmaps(screener):
    """A real fundus image returns both predictions and heatmaps."""

    import cv2
    import numpy as np

    if not SAMPLE_IMAGE.is_file():
        pytest.skip("Preprocessed ODIR test image is missing")

    image = cv2.imread(
        str(SAMPLE_IMAGE),
        cv2.IMREAD_COLOR,
    )

    assert image is not None
    assert image.shape == (512, 512, 3)
    assert image.dtype == np.uint8

    result = screener.screen(image)

    assert set(result["predictions"]) == set(CONDITIONS)
    assert set(result["heatmaps"]) == set(CONDITIONS)

    for condition in CONDITIONS:
        prediction = result["predictions"][condition]

        assert math.isfinite(prediction["raw_logit"])
        assert 0.0 <= prediction["probability"] <= 1.0
        assert prediction["classification"] in (
            "no_concern",
            "uncertain",
            "refer",
        )

        heatmap = result["heatmaps"][condition]

        assert heatmap["status"] == "Valid"

        overlay = heatmap["overlay"]

        assert isinstance(overlay, np.ndarray)
        assert overlay.shape == (512, 512, 3)
        assert overlay.dtype == np.uint8


def load_sample_image(path):
    """Read an existing preprocessed ODIR test image."""

    import cv2
    import numpy as np

    if not path.is_file():
        pytest.skip(f"Preprocessed ODIR image is missing: {path.name}")

    image = cv2.imread(str(path), cv2.IMREAD_COLOR)

    assert image is not None
    assert image.shape == (512, 512, 3)
    assert image.dtype == np.uint8

    return image


def assert_screening_results_equal(actual, expected):
    """Compare predictions, activation status, and overlay pixels."""

    import numpy as np

    assert actual["model_version"] == expected["model_version"]

    assert set(actual["predictions"]) == set(CONDITIONS)
    assert set(actual["heatmaps"]) == set(CONDITIONS)

    assert actual["predictions"] == expected["predictions"]

    for condition in CONDITIONS:
        actual_map = actual["heatmaps"][condition]
        expected_map = expected["heatmaps"][condition]

        assert actual_map["status"] == expected_map["status"]

        if expected_map["overlay"] is None:
            assert actual_map["overlay"] is None
        else:
            assert actual_map["overlay"] is not None

            np.testing.assert_array_equal(
                actual_map["overlay"],
                expected_map["overlay"],
            )


def test_screen_uses_single_model_pass(screener):
    """Screening prepares one image and executes each model head once."""

    image = load_sample_image(SAMPLE_IMAGE)

    model = screener.adapter.model

    counts = {
        "backbone": 0,
        "cataract": 0,
        "glaucoma": 0,
    }

    def count_execution(name):
        def hook(module, inputs, output):
            counts[name] += 1

        return hook

    handles = [
        model.backbone.features[0].register_forward_hook(
            count_execution("backbone")
        ),
        model.cataract_head.register_forward_hook(
            count_execution("cataract")
        ),
        model.glaucoma_head.register_forward_hook(
            count_execution("glaucoma")
        ),
    ]

    try:
        with patch.object(
            screener.adapter,
            "prepare_image",
            wraps=screener.adapter.prepare_image,
        ) as prepare_image:

            result = screener.screen(image)

            assert prepare_image.call_count == 1

        assert counts["backbone"] == 1
        assert counts["cataract"] == 1
        assert counts["glaucoma"] == 1

        assert set(result["predictions"]) == set(CONDITIONS)
        assert set(result["heatmaps"]) == set(CONDITIONS)

    finally:
        for handle in handles:
            handle.remove()


def test_prediction_and_cam_logits_match(screener):
    """Single-pass CAM and standard inference produce matching logits."""

    import numpy as np

    image = load_sample_image(SAMPLE_IMAGE)

    standard = screener.predict(image)
    screening = screener.screen(image)

    for condition in CONDITIONS:
        expected = standard[condition]
        actual = screening["predictions"][condition]

        np.testing.assert_allclose(
            actual["raw_logit"],
            expected["raw_logit"],
            rtol=1e-5,
            atol=1e-6,
        )

        np.testing.assert_allclose(
            actual["probability"],
            expected["probability"],
            rtol=1e-5,
            atol=1e-6,
        )

        assert actual["classification"] == expected["classification"]
        assert actual["threshold"] == expected["threshold"]

        assert (
            actual["uncertain_margin"]
            == expected["uncertain_margin"]
        )

        heatmap = screening["heatmaps"][condition]

        assert heatmap["status"] == "Valid"
        assert heatmap["overlay"] is not None
        assert heatmap["overlay"].shape == (512, 512, 3)
        assert heatmap["overlay"].dtype == np.uint8


def test_sequential_screening_is_consistent(screener):
    """Three sequential requests produce identical screening results."""

    image = load_sample_image(SAMPLE_IMAGE)

    baseline = screener.screen(image)

    for _ in range(2):
        result = screener.screen(image)

        assert_screening_results_equal(result, baseline)


def test_concurrent_screening_is_consistent(screener):
    """Concurrent requests must not mix predictions or heatmaps."""

    images = [
        load_sample_image(SAMPLE_IMAGE),
        load_sample_image(SECOND_SAMPLE_IMAGE),
    ]

    baselines = [
        screener.screen(image)
        for image in images
    ]

    barrier = Barrier(2)

    def concurrent_screen(index):
        barrier.wait(timeout=30)

        return screener.screen(images[index])

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(concurrent_screen, index)
            for index in range(2)
        ]

        results = [
            future.result(timeout=60)
            for future in futures
        ]

    for actual, expected in zip(results, baselines):
        assert_screening_results_equal(actual, expected)


def test_interface_lifecycle_and_error_recovery():
    """Verify recovery, automatic closure, and closed-interface guards."""

    from backend.real_model.interface import RealScreeningInterface

    deployment, _ = load_frozen_settings()
    checkpoint_path = PROJECT_ROOT / deployment["checkpoint"]

    if not checkpoint_path.is_file():
        pytest.skip("Approved seed-42 checkpoint is missing")

    image = load_sample_image(SAMPLE_IMAGE)

    with RealScreeningInterface() as interface:
        baseline = interface.screen(image)

        with patch.object(
            interface.gradcam,
            "generate",
            side_effect=RuntimeError("Injected inference failure"),
        ):
            with pytest.raises(
                RuntimeError,
                match="Injected inference failure",
            ):
                interface.screen(image)

        recovered = interface.screen(image)

        assert_screening_results_equal(recovered, baseline)

    assert interface._closed is True

    interface.close()
    interface.close()

    assert interface._closed is True

    actions = [
        lambda: interface.predict(image),
        lambda: interface.heatmap(image, "cataract"),
        lambda: interface.heatmap(image, "glaucoma"),
        lambda: interface.screen(image),
        lambda: interface.__enter__(),
    ]

    for action in actions:
        with pytest.raises(
            RuntimeError,
            match="Real-model interface is closed",
        ):
            action()


def test_metadata_and_calibration_provenance():
    """Verify one settings load and consistent model provenance."""

    from backend.real_model import adapter, calibration
    from backend.real_model import interface as interface_module

    deployment, _ = load_frozen_settings()
    checkpoint_path = PROJECT_ROOT / deployment["checkpoint"]

    if not checkpoint_path.is_file():
        pytest.skip("Approved seed-42 checkpoint is missing")

    calibration_bytes = (
        calibration.SETTINGS_PATH.read_bytes()
    )

    normalized_bytes = calibration_bytes.replace(
        b"\r\n", b"\n"
    )

    expected_hash = hashlib.sha256(
        normalized_bytes
    ).hexdigest()

    assert expected_hash == EXPECTED_CALIBRATION_SHA256

    with patch.object(
        adapter,
        "load_frozen_settings",
        wraps=adapter.load_frozen_settings,
    ) as loader:

        with patch.object(
            interface_module,
            "load_model_metadata",
            wraps=interface_module.load_model_metadata,
        ) as metadata_loader:

            with interface_module.RealScreeningInterface() as interface:
                metadata = interface.metadata
                settings = interface.adapter.settings

                assert loader.call_count == 1
                assert metadata_loader.call_count == 1

                args = metadata_loader.call_args.args

                assert args[0] is interface.adapter.deployment
                assert args[1] is settings

                assert metadata["seed"] == 42
                assert metadata["is_mock"] is False

                assert metadata["version_id"] == (
                    "shared-resnet50-seed42-task12-v1"
                )

                assert (
                    metadata["checkpoint_sha256"]
                    == EXPECTED_CHECKPOINT_SHA256
                )

                assert (
                    metadata["training_commit"]
                    == EXPECTED_TRAINING_COMMIT
                )

                assert (
                    metadata["calibration_file_sha256"]
                    == expected_hash
                )

                assert metadata["calibration_hash_representation"] == (
                    "LF-normalized bytes"
                )

                for condition in CONDITIONS:
                    coefficients = metadata["platt_coefficients"][
                        condition
                    ]

                    assert (
                        coefficients["scale"]
                        == settings[condition]["scale"]
                    )

                    assert (
                        coefficients["offset"]
                        == settings[condition]["offset"]
                    )

                    assert (
                        metadata["thresholds"][condition]
                        == settings[condition]["threshold"]
                    )

                    assert (
                        metadata["uncertain_margins"][condition]
                        == settings[condition]["uncertain_margin"]
                    )