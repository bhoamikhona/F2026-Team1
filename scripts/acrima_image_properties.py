"""Measure simple properties of the original ACRIMA images, by label.

Read-only check for the ACRIMA investigation. No model is run. The script reads
the original images, the ACRIMA labels file and the saved glaucoma logits from
the frozen external run, then writes per-image properties and a summary.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LABELS = PROJECT_ROOT / "labels/external/acrima_labels.csv"
PREDICTIONS = PROJECT_ROOT / "results/external/frozen_run_20261030/predictions.csv"
DATA_ROOT = PROJECT_ROOT / "data"
PROPERTIES = ["width", "height", "file_kb", "mean_r", "mean_g", "mean_b",
              "brightness", "contrast", "laplacian_var"]


def image_properties(path):
    """Size, colour, brightness, contrast and a simple sharpness measure."""
    with Image.open(path) as image:
        width, height = image.size
        mode = image.mode
        has_exif = bool(image.getexif()) or "exif" in image.info
        tables = getattr(image, "quantization", None) or {}
        quantization = json.dumps({str(k): list(v) for k, v in sorted(tables.items())})
        rgb = np.asarray(image.convert("RGB"), dtype=np.float64)
    gray = rgb.mean(axis=2)
    laplacian = (4 * gray[1:-1, 1:-1] - gray[:-2, 1:-1] - gray[2:, 1:-1]
                 - gray[1:-1, :-2] - gray[1:-1, 2:])
    return {
        "mode": mode,
        "has_exif": int(has_exif),
        "quantization": quantization,
        "width": width,
        "height": height,
        "file_kb": path.stat().st_size / 1024,
        "mean_r": rgb[..., 0].mean(),
        "mean_g": rgb[..., 1].mean(),
        "mean_b": rgb[..., 2].mean(),
        "brightness": gray.mean(),
        "contrast": gray.std(),
        "laplacian_var": laplacian.var(),
    }


def saved_logits():
    """Seed 42 glaucoma logits for ACRIMA, keyed by (model_kind, path)."""
    logits = {}
    with PREDICTIONS.open(newline="") as handle:
        for row in csv.DictReader(handle):
            if (row["dataset"] == "ACRIMA" and row["disease"] == "glaucoma"
                    and row["seed"] == "42"):
                logits[(row["model_kind"], row["path"])] = float(row["raw_logit"])
    return logits


def spearman(x, y):
    return float(spearmanr(x, y)[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    logits = saved_logits()
    rows = []
    with LABELS.open(newline="") as handle:
        for label_row in csv.DictReader(handle):
            row = {"path": label_row["path"], "glaucoma": int(label_row["glaucoma"])}
            row.update(image_properties(DATA_ROOT / label_row["path"]))
            row["shared_logit"] = logits[("shared", label_row["path"])]
            row["single_logit"] = logits[("single", label_row["path"])]
            rows.append(row)
    if len(rows) != 705 or sum(r["glaucoma"] for r in rows) != 396:
        raise ValueError("Unexpected ACRIMA counts")

    labels = np.array([r["glaucoma"] for r in rows])
    shared = np.array([r["shared_logit"] for r in rows])
    single = np.array([r["single_logit"] for r in rows])

    summary = {"images": len(rows), "glaucoma": int(labels.sum()),
               "non_square_images": sum(r["width"] != r["height"] for r in rows),
               "file_encoding": {
                   group: {
                       "modes": sorted({r["mode"] for r in rows if r["glaucoma"] == value}),
                       "images_with_exif": sum(r["has_exif"] for r in rows
                                               if r["glaucoma"] == value),
                       "distinct_quantization_tables": len(
                           {r["quantization"] for r in rows if r["glaucoma"] == value}),
                   }
                   for group, value in (("normal", 0), ("glaucoma", 1))
               },
               "distinct_quantization_tables_overall": len({r["quantization"] for r in rows}),
               "properties": {}}
    for name in PROPERTIES:
        values = np.array([r[name] for r in rows], dtype=np.float64)
        summary["properties"][name] = {
            "median_normal": float(np.median(values[labels == 0])),
            "median_glaucoma": float(np.median(values[labels == 1])),
            "auc_for_label": float(roc_auc_score(labels, values)),
            "spearman_shared_logit": spearman(values, shared),
            "spearman_single_logit": spearman(values, single),
        }

    width = np.array([r["width"] for r in rows], dtype=np.float64)
    summary["width_quantiles"] = {
        group: dict(zip(["0", "10", "25", "50", "75", "90", "100"],
                        np.percentile(width[labels == value],
                                      [0, 10, 25, 50, 75, 90, 100]).tolist()))
        for group, value in (("normal", 0), ("glaucoma", 1))
    }
    summary["glaucoma_wider_than_every_normal"] = int(
        (width[labels == 1] > width[labels == 0].max()).sum())
    summary["glaucoma_within_normal_width_range"] = int(
        ((width[labels == 1] >= width[labels == 0].min())
         & (width[labels == 1] <= width[labels == 0].max())).sum())
    summary["within_label_spearman_width"] = {
        group: {"shared": spearman(width[labels == value], shared[labels == value]),
                "single": spearman(width[labels == value], single[labels == value])}
        for group, value in (("normal", 0), ("glaucoma", 1))
    }
    number = np.array([int(Path(r["path"]).name[2:5]) for r in rows])
    summary["spearman_image_number_width"] = {
        group: spearman(number[labels == value], width[labels == value])
        for group, value in (("normal", 0), ("glaucoma", 1))
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / "image_properties.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
