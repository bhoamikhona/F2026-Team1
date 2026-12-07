"""Upload check for the DUAL app: does the photo have a camera border?

This is a border check, not a close-up detector. It looks for the dark (or
white) camera border that a full fundus photo has around the round image of
the retina. A close-up crop of the optic disc, like the ACRIMA photos, has
retina in the corners instead of border, so it fails this check.

Why: the model was trained on full fundus photos and is near chance on the
ACRIMA close-ups (AUROC 0.51). See documents/evaluation/acrima_investigation.md
for that finding.

Rule: look at the four corners of the photo. A corner counts as border when it
is almost black or almost white. The photo passes when at least 3 of the 4
corners are border.
    cropped   fewer than 3 corners are border (no camera border found)

Limitation: the check only sees the corners, not what is inside the photo. A
close-up with a black border added around it passes. Tested on ACRIMA: all
705 crops fail as they are, and all 705 pass once padded with black (even a
border 3% of the shorter side). So it catches unpadded crops like ACRIMA's,
not padded ones.

This runs after quality_check.py and only in the app, never in the evaluation
pipeline, so it does not change which test images are scored.

Settings come from ODIR training photos only: in all 4,807 of them every
corner is exactly 0 (black) or 255 (white). The limits below leave room for
JPEG noise and other cameras. External sets were not used to set them.
"""
import cv2

import quality_check as qc

CORNER_FRAC = 0.04       # corner patch side, as a share of the shorter side
DARK_MAX = 30            # corner mean at or below this = dark border
BRIGHT_MIN = 225         # corner mean at or above this = white border
MIN_BORDER_CORNERS = 3   # corners that must be border for the photo to pass

REASONS = {
    "cropped": "This photo is a close-up, not a full fundus photo",
}


def corner_means(img):
    """Mean brightness of the four corner patches."""
    gray = cv2.cvtColor(qc._resize(img), cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    k = max(4, round(min(h, w) * CORNER_FRAC))
    patches = [gray[:k, :k], gray[:k, -k:], gray[-k:, :k], gray[-k:, -k:]]
    return [float(p.mean()) for p in patches]


def border_corners(img):
    """How many of the four corners are camera border."""
    return sum(
        1 for m in corner_means(img) if m <= DARK_MAX or m >= BRIGHT_MIN
    )


def check(photo):
    """Return (status, reason). status is "passed" or "failed"; reason is None when passed."""
    img = qc._load(photo)
    if img is None or img.size == 0:
        return "failed", "unreadable"
    if border_corners(img) < MIN_BORDER_CORNERS:
        return "failed", "cropped"
    return "passed", None
