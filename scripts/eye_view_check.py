"""Upload check for the DUAL app: does the photo have a camera border?

This is a border check, not a close-up detector. It looks for the dark (or
white) camera border that a full fundus photo has around the round image of
the retina. A close-up crop of the optic disc, like the ACRIMA photos, has
retina in the corners instead of border, so it fails this check.

Why: the model was trained on full fundus photos and is near chance on the
ACRIMA close-ups (AUROC 0.51). See documents/evaluation/acrima_investigation.md
for that finding.

Rule: a pixel counts as border when it is almost black or almost white. The
photo passes when either
  1. at least 3 of its 4 corners are border, or
  2. at least half of the thin strip along its outer edge is border.
    cropped   neither holds (no camera border found)

Why the second test: some real full fundus photos are framed tighter than
ODIR's, so the round image reaches the photo edges and covers two or more
corners. Such a photo failed the corner test alone, but its edge is still
mostly border (a tightly framed outside photo: 70%). A close-up crop has
retina along almost its whole edge.

Limitation: the check only sees the corners and edge, not what is inside. A
close-up with a black border added around it passes. Tested on ACRIMA: all
705 crops fail as they are, and all 705 pass once padded with black (even a
border 3% of the shorter side). So it catches unpadded crops like ACRIMA's,
not padded ones.

Two more known limitations (both photos are refused as "cropped"):
  - A border that is dark grey instead of black (corner means about 43) does
    not count as border. A looser dark limit was checked against all 705
    ACRIMA crops: 40 lets 11 through, 50 lets 35, 60 lets 59. Treating flat
    dark corners as border let 25 to 48 through. So the limit stays at 30.
  - A photo cropped tight on all four sides has no border left to find.

This runs after quality_check.py and only in the app, never in the evaluation
pipeline, so it does not change which test images are scored.

Settings come from ODIR training photos only: in all 4,807 of them every
corner is exactly 0 (black) or 255 (white). The limits below leave room for
JPEG noise and other cameras. The edge limit (50%) sits well below the lowest
edge share in the 4,807 ODIR training photos (62%; the same holds for all
7,000). Exploratory: the ACRIMA edge shares (highest 48%) were already known
when this limit was chosen, so ACRIMA is not an independent test of it.
"""
import cv2
import numpy as np

import quality_check as qc

CORNER_FRAC = 0.04       # corner patch side, as a share of the shorter side
DARK_MAX = 30            # corner mean at or below this = dark border
BRIGHT_MIN = 225         # corner mean at or above this = white border
MIN_BORDER_CORNERS = 3   # corners that must be border for the photo to pass
EDGE_FRAC = 0.01         # edge strip width, as a share of the shorter side
MIN_BORDER_EDGE = 0.5    # share of the edge strip that must be border (second way to pass)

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


def border_edge_share(img):
    """Share of the strip along the photo's outer edge that is camera border."""
    gray = cv2.cvtColor(qc._resize(img), cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    t = max(2, round(min(h, w) * EDGE_FRAC))
    border = (gray <= DARK_MAX) | (gray >= BRIGHT_MIN)
    strip = np.concatenate([
        border[:t, :].ravel(), border[-t:, :].ravel(),
        border[t:-t, :t].ravel(), border[t:-t, -t:].ravel(),
    ])
    return float(strip.mean())


def check(photo):
    """Return (status, reason). status is "passed" or "failed"; reason is None when passed."""
    img = qc._load(photo)
    if img is None or img.size == 0:
        return "failed", "unreadable"
    if (border_corners(img) < MIN_BORDER_CORNERS
            and border_edge_share(img) < MIN_BORDER_EDGE):
        return "failed", "cropped"
    return "passed", None
