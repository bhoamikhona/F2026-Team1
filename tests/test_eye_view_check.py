"""Tests for scripts/eye_view_check.py (the full-view upload check for the DUAL app).

Run from the repo folder:  python -m pytest tests/test_eye_view_check.py
"""
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import eye_view_check as ev  # noqa: E402

ODIR = REPO / "data/Internal/ODIR-5K/Training Images"
ACRIMA = REPO / "data/External/ACRIMA"


def png(img):
    return cv2.imencode(".png", img)[1].tobytes()


def full_view(h=1000, w=1500, border=0, cut=False):
    """A reddish disc on a plain border, like a full fundus camera photo."""
    img = np.full((h, w, 3), border, np.uint8)
    r = int(h * (0.6 if cut else 0.45))
    cv2.circle(img, (w // 2, h // 2), r, (40, 90, 180), -1)
    return img


def close_up(h=400, w=400):
    """Retina all the way to the edges, like a tight optic disc crop."""
    rng = np.random.default_rng(0)
    img = np.empty((h, w, 3), np.uint8)
    img[:] = (40, 90, 180)
    noise = rng.integers(-20, 20, (h, w, 3))
    img = np.clip(img.astype(int) + noise, 0, 255).astype(np.uint8)
    cv2.circle(img, (w // 2, h // 2), w // 5, (150, 200, 240), -1)  # bright disc
    return img


def test_full_view_on_black_border_passes():
    assert ev.check(png(full_view())) == ("passed", None)


def test_full_view_on_white_border_passes():
    assert ev.check(png(full_view(border=255))) == ("passed", None)


def test_circle_cut_top_and_bottom_passes():
    # some cameras cut the circle at the top and bottom (ORIGA); corners stay border
    assert ev.check(png(full_view(cut=True))) == ("passed", None)


def test_close_up_fails():
    assert ev.check(png(close_up())) == ("failed", "cropped")


def test_two_border_corners_fail():
    img = close_up()
    img[:30, :30] = 0
    img[:30, -30:] = 0
    assert ev.border_corners(img) == 2
    assert ev.check(png(img)) == ("failed", "cropped")


def test_three_border_corners_pass():
    img = close_up()
    img[:30, :30] = 0
    img[:30, -30:] = 0
    img[-30:, :30] = 0
    assert ev.check(png(img)) == ("passed", None)


def tight_full_view(h=600, w=600):
    """A full fundus photo framed tight: the circle sits low and covers the bottom corners."""
    img = np.zeros((h, w, 3), np.uint8)
    cv2.circle(img, (w // 2, int(h * 0.9)), int(h * 0.55), (40, 90, 180), -1)
    return img


def test_tight_full_view_passes_by_edge():
    # outside photo case: only 2 corners are border, but most of the edge is
    img = tight_full_view()
    assert ev.border_corners(img) < ev.MIN_BORDER_CORNERS
    assert ev.border_edge_share(img) >= ev.MIN_BORDER_EDGE
    assert ev.check(png(img)) == ("passed", None)


def test_close_up_edge_share_is_low():
    assert ev.border_edge_share(close_up()) < ev.MIN_BORDER_EDGE


def test_padded_close_up_passes_known_limitation():
    # border check only: a close-up with a black border added passes (see docstring)
    img = cv2.copyMakeBorder(close_up(), 12, 12, 12, 12, cv2.BORDER_CONSTANT, value=0)
    assert ev.check(png(img)) == ("passed", None)


def test_unreadable_file():
    assert ev.check(b"not a photo") == ("failed", "unreadable")
    assert ev.check(b"") == ("failed", "unreadable")


def test_reasons():
    assert set(ev.REASONS) == {"cropped"}


@pytest.mark.skipif(not ODIR.exists(), reason="ODIR photos not in data/")
def test_odir_photos_pass():
    photos = sorted(ODIR.glob("*.jpg"))[:50]
    assert photos
    for photo in photos:
        assert ev.check(photo) == ("passed", None), photo.name


@pytest.mark.skipif(not ACRIMA.exists(), reason="ACRIMA photos not in data/")
def test_acrima_close_ups_fail():
    # ACRIMA is test only; it is used here to confirm the rule, not to set it
    photos = sorted(p for p in ACRIMA.rglob("*") if p.suffix.lower() == ".jpg")[:50]
    assert photos
    for photo in photos:
        assert ev.check(photo) == ("failed", "cropped"), photo.name
