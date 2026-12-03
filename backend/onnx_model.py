"""ONNX screening runtime, adapted from Anel's dual-onnx-render-test.
Uses Negar's frozen Platt calibration (Task 12, SCRUM-45/56) and the exported seed-42 model.
Only a single runtime session is loaded per process. No PyTorch is imported.
"""
import hashlib
import os
import threading
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from matplotlib import colormaps

from .onnx_calibration import (
    CONDITIONS, SETTINGS_PATH, load_frozen_settings, verify_checkpoint,
    calibrate_logit, classify_probability,
)

VERSION = "shared-resnet50-seed42-task12-onnx-v1"
MODEL_SHA256 = "45b03285b61dda12eb02091dd1ae51c58012dd2e4305e4035d924976dc092d5e"
SETTINGS_SHA256 = "d1d97e58e25d32892527db0ad459a7b9d555391e5abda924ff33f1700f14db71"
DEFAULT_MODEL_PATH = SETTINGS_PATH.parent / "dual_seed42.onnx"
MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def metadata():
    digest = hashlib.sha256(SETTINGS_PATH.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    if digest != SETTINGS_SHA256:
        raise ValueError("Frozen calibration SHA-256 mismatch")
    deployment, settings = load_frozen_settings()
    return {
        "id": VERSION,
        "thresholds": {c: settings[c]["threshold"] for c in CONDITIONS},
        "uncertain_margins": {c: settings[c]["uncertain_margin"] for c in CONDITIONS},
        "provenance": {
            "runtime": "onnxruntime", "onnx_sha256": MODEL_SHA256,
            "calibration_sha256": digest, "calibration_hash_representation": "LF-normalized bytes",
            "checkpoint": deployment["checkpoint"],
            "checkpoint_sha256": settings["cataract"]["checkpoint_sha256"],
            "seed": deployment["seed"], "calibration_method": "platt",
            "platt_coefficients": {c: {k: settings[c][k] for k in ("scale", "offset")} for c in CONDITIONS},
        },
    }


def prepare_image(image):
    if image.shape != (512, 512, 3) or image.dtype != np.uint8:
        raise ValueError("Expected a 512x512 uint8 BGR image")
    batch = (cv2.cvtColor(image, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0 - MEAN) / STD
    return batch.transpose(2, 0, 1)[None].copy()


def overlay(image, cam):
    # Absence of positive activation is not evidence of absence of disease.
    if cam.shape != (512, 512) or not np.isfinite(cam).all():
        return None
    low, high = float(cam.min()), float(cam.max())
    if high <= 0 or high <= low:
        return None
    cam = (cam - low) / (high - low)
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    heat = colormaps["jet"](cam)[..., :3].astype(np.float32)
    mixed = np.clip((0.6 * rgb + 0.4 * heat) * 255, 0, 255).astype(np.uint8)
    return cv2.cvtColor(mixed, cv2.COLOR_RGB2BGR)


class OnnxScreening:
    def __init__(self, session, settings):
        self.session = session
        self.settings = settings
        self.lock = threading.Lock()

    def screen(self, image):
        with self.lock:
            cataract, glaucoma, cams = self.session.run(
                ["cataract", "glaucoma", "cams"], {"image": prepare_image(image)}
            )
            if cataract.shape != (1, 1) or glaucoma.shape != (1, 1) or cams.shape != (1, 2, 512, 512):
                raise ValueError("Unexpected ONNX output shape")
            predictions, heatmaps = {}, {}
            for index, condition in enumerate(CONDITIONS):
                raw = float((cataract, glaucoma)[index][0, 0])
                probability = calibrate_logit(raw, self.settings[condition])
                predictions[condition] = {
                    "raw_score": raw, "calibrated_score": probability,
                    "result": classify_probability(probability, self.settings[condition]),
                }
                heatmaps[condition] = overlay(image, cams[0, index])
            return predictions, heatmaps


@lru_cache(maxsize=1)
def get_runtime():
    import onnxruntime as ort

    metadata()  # validate calibration before loading
    _, settings = load_frozen_settings()
    model_path = Path(os.environ.get("DUAL_ONNX_MODEL_PATH", str(DEFAULT_MODEL_PATH)))
    verify_checkpoint(model_path, MODEL_SHA256)
    options = ort.SessionOptions()
    options.intra_op_num_threads = int(os.environ.get("ORT_THREADS", "1"))
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(model_path), options, providers=["CPUExecutionProvider"])
    return OnnxScreening(session, settings)
