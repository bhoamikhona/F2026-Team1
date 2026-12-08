"""Check experimental image handling and the paired comparison."""
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from investigate_acrima_scale import half_scale, paired_auc_interval


def test_padding_preserves_rgb_and_does_not_modify_input():
    image = np.full((512, 512, 3), [20, 80, 160], dtype=np.uint8)
    original = image.copy()
    output = half_scale(image)
    assert np.array_equal(image, original)
    assert output.shape == image.shape and output.dtype == image.dtype
    assert np.all(output[128:384, 128:384] == [20, 80, 160])
    outside = output.copy()
    outside[128:384, 128:384] = 0
    assert not outside.any()


def test_resize_uses_all_quadrants_without_flipping():
    image = np.zeros((512, 512, 3), np.uint8)
    for y, x, value in [(0, 0, 10), (0, 256, 60), (256, 0, 120), (256, 256, 240)]:
        image[y:y+256, x:x+256] = value
    output = half_scale(image)
    assert [int(output[y, x, 0]) for y, x in [(150,150),(150,350),(350,150),(350,350)]] == [10,60,120,240]


def test_bad_image_rejected():
    with pytest.raises(ValueError):
        half_scale(np.zeros((256, 256, 3), np.uint8))
    with pytest.raises(ValueError):
        half_scale(np.zeros((512, 512, 3), np.float32))


def test_identical_scores_have_zero_paired_difference():
    assert paired_auc_interval([0, 0, 1, 1], [-2, 1, 0, 2], [-2, 1, 0, 2]) == [0.0, 0.0]
