"""Check the in-memory preprocessing used by the size-equalization test."""
from pathlib import Path
import sys

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from investigate_acrima_size import prepare


def decode(data):
    return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)


def test_output_is_512_and_input_is_not_modified():
    image = np.full((700, 700, 3), [30, 90, 200], dtype=np.uint8)
    original = image.copy()
    for equalize in (False, True):
        out = decode(prepare(image, equalize))
        assert out.shape == (512, 512, 3)
    assert np.array_equal(image, original)


def test_without_equalize_matches_existing_preprocessing():
    rng = np.random.default_rng(0)
    image = rng.integers(20, 255, (400, 400, 3), dtype=np.uint8)
    expected = cv2.imencode('.jpg', cv2.resize(image, (512, 512), interpolation=cv2.INTER_AREA))[1].tobytes()
    assert prepare(image, False) == expected


def test_equalize_removes_fine_detail_from_large_images():
    image = np.zeros((1000, 1000, 3), np.uint8)
    # Two-pixel stripes survive a direct resize to 512 but not a 265 px step.
    image[:, (np.arange(1000) // 2) % 2 == 0] = 255
    current = decode(prepare(image, False)).astype(float)
    equalized = decode(prepare(image, True)).astype(float)
    assert equalized.std() < current.std()


def test_bad_input_rejected():
    with pytest.raises(ValueError):
        prepare(None, True)
    with pytest.raises(ValueError):
        prepare(np.zeros((300, 300, 3), np.float32), True)
