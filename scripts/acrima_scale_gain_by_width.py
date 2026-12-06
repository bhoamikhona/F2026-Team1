"""Relate saved ACRIMA score changes from the scale and size tests to original width.

Read-only, exploratory check run after both tests had been seen. No model is
run. Inputs are the saved predictions of the half-scale experiment and the
size-equalization test, and the per-image widths from the image property check.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT_ROOT / "results/acrima_investigation"
WIDTHS = RESULTS / "image_properties_20261203/image_properties.csv"
SCALE = RESULTS / "scale_pilot_20261202/predictions.csv"
SIZE = RESULTS / "size_equalization_20261203/predictions.csv"


def read_logits(path, dataset_filter):
    logits = {}
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            if dataset_filter and row["dataset"] != "ACRIMA":
                continue
            logits[(row["path"], row["condition"])] = float(row["raw_logit"])
    return logits


def spearman(x, y):
    return float(spearmanr(x, y)[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    with WIDTHS.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    paths = [r["path"] for r in rows]
    labels = np.array([int(r["glaucoma"]) for r in rows])
    width = np.array([int(r["width"]) for r in rows])
    scale = read_logits(SCALE, dataset_filter=True)
    size = read_logits(SIZE, dataset_filter=False)

    current = np.array([scale[(p, "original")] for p in paths])
    if not np.array_equal(current, [size[(p, "current")] for p in paths]):
        raise ValueError("The two saved runs disagree on the current logits")
    conditions = {
        "current": current,
        "size_equalized": np.array([size[(p, "size_equalized")] for p in paths]),
        "half_scale": np.array([scale[(p, "half_scale")] for p in paths]),
    }
    if len(paths) != 705 or labels.sum() != 396:
        raise ValueError("Unexpected ACRIMA counts")

    groups = (("normal", 0), ("glaucoma", 1))
    summary = {"images": len(paths), "auroc": {}, "within_label_spearman_width_logit": {},
               "half_scale_change": {}, "glaucoma_width_groups": {}}
    for name, logits in conditions.items():
        summary["auroc"][name] = float(roc_auc_score(labels, logits))
        summary["within_label_spearman_width_logit"][name] = {
            g: spearman(width[labels == v], logits[labels == v]) for g, v in groups}

    change = conditions["half_scale"] - current
    summary["half_scale_change"] = {
        g: {"median": float(np.median(change[labels == v])),
            "spearman_width_change": spearman(width[labels == v], change[labels == v])}
        for g, v in groups}

    low, high = width[labels == 0].min(), width[labels == 0].max()
    summary["normal_width_range"] = [int(low), int(high)]
    for name, mask in (("narrower_than_all_normal", width < low),
                       ("within_normal_range", (width >= low) & (width <= high)),
                       ("wider_than_all_normal", width > high)):
        g = (labels == 1) & mask
        entry = {"n": int(g.sum()), "median_half_scale_change": float(np.median(change[g]))}
        keep = (labels == 0) | g
        if g.sum() >= 50:
            entry["auroc_vs_all_normal"] = {
                c: float(roc_auc_score(labels[keep], conditions[c][keep]))
                for c in ("current", "half_scale")}
        summary["glaucoma_width_groups"][name] = entry

    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
