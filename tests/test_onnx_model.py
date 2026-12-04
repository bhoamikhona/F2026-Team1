"""Unit tests for production ONNX adapter; no database or model binary required."""
import math

import numpy as np
import pytest

from backend import onnx_model as model
from backend.onnx_calibration import load_frozen_settings, calibrate_logit, classify_probability


class FakeSession:
    def __init__(self, invalid=False):
        self.calls = 0
        self.invalid = invalid

    def run(self, names, inputs):
        self.calls += 1
        assert names == ["cataract", "glaucoma", "cams"]
        assert inputs["image"].shape == (1, 3, 512, 512)
        assert inputs["image"].dtype == np.float32
        cams = np.zeros((1, 2, 512, 512), dtype=np.float32)
        cams[0, 0, 100:200, 100:200] = 1
        return (np.array([[float('nan') if self.invalid else 0.0]], dtype=np.float32),
                np.array([[-1.0]], dtype=np.float32), cams)


def test_frozen_metadata():
    info = model.metadata()
    assert info['uncertain_margins']['cataract'] != info['uncertain_margins']['glaucoma']
    assert info['provenance']['onnx_sha256'] == model.MODEL_SHA256
    assert info['provenance']['calibration_sha256'] == model.SETTINGS_SHA256


def test_preprocessing_rgb_and_shape():
    bgr = np.zeros((512, 512, 3), dtype=np.uint8)
    bgr[:, :, 2] = 255
    batch = model.prepare_image(bgr)
    assert batch.shape == (1, 3, 512, 512)
    np.testing.assert_allclose(batch[0, :, 0, 0], (np.array([1, 0, 0]) - model.MEAN) / model.STD, rtol=1e-6)
    assert batch.flags.c_contiguous
    with pytest.raises(ValueError):
        model.prepare_image(np.zeros((256, 256, 3), dtype=np.uint8))


def test_single_pass_predictions_and_missing_heatmap():
    _, settings = load_frozen_settings()
    session = FakeSession()
    runtime = model.OnnxScreening(session, settings)
    predictions, heatmaps = runtime.screen(np.zeros((512, 512, 3), dtype=np.uint8))
    assert session.calls == 1
    for condition, raw in [('cataract', 0.0), ('glaucoma', -1.0)]:
        probability = calibrate_logit(raw, settings[condition])
        assert predictions[condition]['raw_score'] == raw
        assert predictions[condition]['calibrated_score'] == probability
        assert predictions[condition]['result'] == classify_probability(probability, settings[condition])
    assert heatmaps['cataract'].shape == (512, 512, 3)
    assert heatmaps['glaucoma'] is None


@pytest.mark.parametrize('condition', ['cataract', 'glaucoma'])
def test_decision_near_threshold_without_rounding(condition):
    _, settings = load_frozen_settings()
    row = settings[condition]
    threshold, margin = row['threshold'], row['uncertain_margin']
    assert classify_probability(threshold, row) == 'uncertain'
    assert classify_probability(threshold + margin + 1e-7, row) == 'refer'
    assert classify_probability(threshold + margin - 1e-7, row) == 'uncertain'
    assert classify_probability(threshold - margin - 1e-7, row) == 'no_concern'
    assert classify_probability(threshold - margin + 1e-7, row) == 'uncertain'


def test_invalid_predictions_fail_closed():
    _, settings = load_frozen_settings()
    with pytest.raises(ValueError, match='Non-finite'):
        model.OnnxScreening(FakeSession(invalid=True), settings).screen(np.zeros((512, 512, 3), dtype=np.uint8))


@pytest.mark.parametrize('value', [0.0, -1.0, 1.0, math.nan, math.inf])
def test_invalid_heatmaps_are_not_fabricated(value):
    image = np.zeros((512, 512, 3), dtype=np.uint8)
    assert model.overlay(image, np.full((512, 512), value, dtype=np.float32)) is None


def test_real_model_smoke():
    """Runs with the actual approved model when the local artifact is present."""
    import os
    from pathlib import Path

    path = Path(os.environ.get('DUAL_ONNX_MODEL_PATH', str(model.DEFAULT_MODEL_PATH)))
    if not path.is_file():
        pytest.skip('Approved ONNX artifact not available')
    runtime = model.get_runtime()
    predictions, heatmaps = runtime.screen(np.zeros((512, 512, 3), dtype=np.uint8))
    assert set(predictions) == set(heatmaps) == set(model.CONDITIONS)
    for prediction in predictions.values():
        assert math.isfinite(prediction['raw_score'])
        assert 0 <= prediction['calibrated_score'] <= 1
        assert prediction['result'] in ('refer', 'uncertain', 'no_concern')
