"""Run the fixed exploratory ACRIMA size-equalization test, without refitting settings.

Plan: "Fixed size-equalization test plan" in
documents/evaluation/acrima_investigation.md. All image handling is in memory;
no image files are written.
"""

import argparse
import csv
from datetime import datetime, timezone
import importlib.metadata
import io
import json
from pathlib import Path
import subprocess

import cv2
import numpy as np
from PIL import Image
from scipy.stats import spearmanr
import torch

from calibrate_models import PROJECT_ROOT, file_sha256
from calibrate_shared_models import load_model, checkpoint_path
from external_metrics import calculate_metrics, probabilities
from fundus_dataset import get_validation_transform
from investigate_acrima_scale import paired_auc_interval
from preprocess_images import crop_fundus, TARGET_SIZE

FROZEN = PROJECT_ROOT / "results/external/frozen_run_20261030"
SETTINGS = PROJECT_ROOT / "results/calibration/frozen_settings.json"
LABELS = PROJECT_ROOT / "labels/external/acrima_labels.csv"
EQUAL_SIZE = 265


def prepare(image_bgr, equalize):
    """Apply the existing preprocessing, optionally with the fixed 265 px step.

    Returns JPEG bytes encoded with OpenCV defaults, as preprocessing does.
    """
    if image_bgr is None or image_bgr.ndim != 3 or image_bgr.dtype != np.uint8:
        raise ValueError("Expected a decoded uint8 BGR image")
    image = crop_fundus(image_bgr)
    if equalize:
        image = cv2.resize(image, (EQUAL_SIZE, EQUAL_SIZE), interpolation=cv2.INTER_AREA)
    image = cv2.resize(image, (TARGET_SIZE, TARGET_SIZE), interpolation=cv2.INTER_AREA)
    ok, encoded = cv2.imencode(".jpg", image)
    if not ok:
        raise ValueError("JPEG encoding failed")
    return encoded.tobytes()


def infer(model, images, name):
    """Score a list of 512 x 512 RGB PIL images with the existing normalization."""
    transform = get_validation_transform()
    output = []
    with torch.inference_mode():
        for start in range(0, len(images), 8):
            batch = [transform(image) for image in images[start:start + 8]]
            _, glaucoma = model(torch.stack(batch))
            values = glaucoma.reshape(-1)
            if len(values) != len(batch) or not torch.isfinite(values).all():
                raise ValueError("Invalid model output")
            output.extend(values.tolist())
            if start % 128 == 0:
                print(f"  {name}: {len(output)}/{len(images)}", flush=True)
    return np.asarray(output)


def load_rgb(source):
    with Image.open(source) as image:
        rgb = image.convert("RGB")
    if rgb.size != (TARGET_SIZE, TARGET_SIZE):
        raise ValueError("Unexpected processed image size")
    return rgb


def within_label_spearman(labels, widths, logits):
    return {group: float(spearmanr(widths[labels == value], logits[labels == value])[0])
            for group, value in (("normal", 0), ("glaucoma", 1))}


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = dict(status="running", started_utc=datetime.now(timezone.utc).isoformat(),
                    exploratory=True, seed=42, model_kind="shared", device="cpu", threads=4,
                    batch_size=8,
                    transformation=f"crop_fundus, {EQUAL_SIZE}x{EQUAL_SIZE} INTER_AREA, "
                                   f"{TARGET_SIZE}x{TARGET_SIZE} INTER_AREA, default JPEG",
                    bootstrap=dict(replicates=2000, seed=42, unit="image", paired=True),
                    commit=subprocess.check_output(["git", "rev-parse", "HEAD"],
                                                   cwd=PROJECT_ROOT, text=True).strip(),
                    versions={name: importlib.metadata.version(name) for name in
                              ["torch", "torchvision", "numpy", "pillow", "opencv-python",
                               "scikit-learn", "scipy"]},
                    hashes={})
    manifest_path = args.output / "manifest.json"
    write_json(manifest_path, manifest)
    try:
        saved_manifest = json.loads((FROZEN / "run_manifest.json").read_text())
        hashes = manifest["hashes"]

        def fingerprint(path):
            value = file_sha256(path)
            hashes[path.relative_to(PROJECT_ROOT).as_posix()] = value
            return value

        if fingerprint(SETTINGS) != saved_manifest["settings_sha256"]:
            raise ValueError("Frozen settings changed")
        settings = json.loads(SETTINGS.read_text())
        selected = [r for r in settings["runs"]
                    if (r["model_kind"], r["seed"], r["disease"]) == ("shared", 42, "glaucoma")]
        if len(selected) != 1:
            raise ValueError("Expected one shared seed-42 glaucoma setting")
        s = selected[0]
        metric_settings = dict(scale=s["scale"], offset=s["offset"],
                               threshold=s["threshold"], margin=s["uncertain_margin"])
        with (FROZEN / "predictions.csv").open(newline="") as handle:
            saved = {r["path"]: r for r in csv.DictReader(handle)
                     if (r["dataset"], r["model_kind"], r["seed"], r["disease"])
                     == ("ACRIMA", "shared", "42", "glaucoma")}
        fingerprint(FROZEN / "predictions.csv")
        for name in ["investigate_acrima_size.py", "investigate_acrima_scale.py",
                     "preprocess_images.py", "fundus_dataset.py", "dual_model.py",
                     "resnet_backbone.py", "external_metrics.py", "calibrate_shared_models.py"]:
            fingerprint(PROJECT_ROOT / "scripts" / name)
        fingerprint(PROJECT_ROOT / "documents/evaluation/acrima_investigation.md")
        fingerprint(checkpoint_path(42))

        if fingerprint(LABELS) != saved_manifest["input_sha256"][LABELS.relative_to(PROJECT_ROOT).as_posix()]:
            raise ValueError("Labels changed")
        with LABELS.open(newline="") as handle:
            rows = list(csv.DictReader(handle))
        if len(rows) != 705 or set(saved) != {r["path"] for r in rows}:
            raise ValueError("Missing or duplicate image paths")

        current_images, equalized_images, widths = [], [], []
        for row in rows:
            if row["split"] != "test" or int(row["glaucoma"]) != int(saved[row["path"]]["label"]):
                raise ValueError("Labels do not match saved predictions")
            processed = PROJECT_ROOT / Path("Preprocessed", *Path(row["path"]).parts[1:])
            stored_bytes = processed.read_bytes()
            key = processed.relative_to(PROJECT_ROOT).as_posix()
            if file_sha256(processed) != saved_manifest["input_sha256"][key]:
                raise ValueError("Processed image changed")
            hashes[key] = saved_manifest["input_sha256"][key]
            original = cv2.imread(str(PROJECT_ROOT / "data" / row["path"]))
            if original is None:
                raise ValueError(f"Could not read {row['path']}")
            widths.append(original.shape[1])
            if prepare(original, equalize=False) != stored_bytes:
                raise ValueError(f"Preprocessing does not reproduce {key}")
            current_images.append(load_rgb(io.BytesIO(stored_bytes)))
            equalized_images.append(load_rgb(io.BytesIO(prepare(original, equalize=True))))
        print("Pre-checks passed: hashes match and preprocessing reproduces stored images",
              flush=True)

        labels = np.array([int(r["glaucoma"]) for r in rows])
        widths = np.array(widths)
        torch.set_num_threads(4)
        model, _ = load_model(42)
        current = infer(model, current_images, "current")
        error = float(np.max(np.abs(current - [float(saved[r["path"]]["raw_logit"]) for r in rows])))
        if error > 1e-4:
            raise ValueError(f"Baseline reproduction failed: {error}")
        equalized = infer(model, equalized_images, "size-equalized")

        summary = dict(dataset="ACRIMA", images=len(rows), glaucoma=int(labels.sum()),
                       baseline_max_logit_difference=error, conditions={})
        with (args.output / "predictions.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["path", "label", "original_width", "condition",
                                                        "raw_logit", "probability", "decision"])
            writer.writeheader()
            for condition, logits in [("current", current), ("size_equalized", equalized)]:
                metrics, _ = calculate_metrics(labels, logits, **metric_settings)
                summary["conditions"][condition] = dict(
                    metrics[1], within_label_spearman_width=within_label_spearman(labels, widths, logits))
                probs = probabilities(s["scale"] * logits + s["offset"])
                for row, width, logit, p in zip(rows, widths, logits, probs, strict=True):
                    decision = ("Uncertain, refer" if abs(p - s["threshold"]) <= s["uncertain_margin"]
                                else "Refer" if p >= s["threshold"] else "No concern")
                    writer.writerow(dict(path=row["path"], label=row["glaucoma"], original_width=int(width),
                                         condition=condition, raw_logit=float(logit),
                                         probability=float(p), decision=decision))
        summary["auroc_difference"] = (summary["conditions"]["size_equalized"]["auroc"]
                                       - summary["conditions"]["current"]["auroc"])
        summary["auroc_difference_ci95"] = paired_auc_interval(labels, current, equalized)
        write_json(args.output / "summary.json", summary)
        print("AUROC difference:", summary["auroc_difference"], summary["auroc_difference_ci95"])
        manifest.update(status="complete", finished_utc=datetime.now(timezone.utc).isoformat())
    except Exception as exc:
        manifest.update(status="failed", error=str(exc))
        raise
    finally:
        write_json(manifest_path, manifest)


if __name__ == "__main__":
    main()
