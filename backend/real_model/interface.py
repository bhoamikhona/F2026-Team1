"""Isolated real-model screening interface for SCRUM-107."""

import threading

from .adapter import RealModelAdapter
from .gradcam import CONDITIONS, RealGradCAM
from .metadata import load_model_metadata


class RealScreeningInterface:
    """Coordinate single-pass predictions and disease-specific CAMs."""

    def __init__(self):
        self._lock = threading.RLock()
        self.adapter = RealModelAdapter()

        self.metadata = load_model_metadata(
            self.adapter.deployment,
            self.adapter.settings,
        )

        self.gradcam = RealGradCAM(self.adapter.model)
        self._closed = False

    def _check_open(self):
        if self._closed:
            raise RuntimeError("Real-model interface is closed")

    def predict(self, image_bgr):
        """Return calibrated predictions for both conditions."""

        with self._lock:
            self._check_open()
            return self.adapter.predict(image_bgr)

    def heatmap(self, image_bgr, condition):
        """Return a condition-specific overlay and activation status."""

        if condition not in CONDITIONS:
            raise ValueError(f"Unsupported condition: {condition}")

        with self._lock:
            self._check_open()

            tensor = self.adapter.prepare_image(image_bgr)
            _, cams = self.gradcam.generate(tensor)

            cam, status = cams[condition]

            overlay = self.gradcam.create_overlay(
                image_bgr,
                cam,
            )

            return {
                "overlay": overlay,
                "status": status,
            }

    def screen(self, image_bgr):
        """Return both predictions and heatmaps in one forward pass."""

        with self._lock:
            self._check_open()

            tensor = self.adapter.prepare_image(image_bgr)

            logits, cams = self.gradcam.generate(tensor)

            predictions = self.adapter.calibrate_predictions(
                logits
            )

            heatmaps = {}

            for condition in CONDITIONS:
                cam, status = cams[condition]

                overlay = self.gradcam.create_overlay(
                    image_bgr,
                    cam,
                )

                heatmaps[condition] = {
                    "overlay": overlay,
                    "status": status,
                }

            return {
                "model_version": self.metadata["version_id"],
                "predictions": predictions,
                "heatmaps": heatmaps,
            }

    def close(self):
        """Close the interface and release Grad-CAM resources."""

        with self._lock:
            if not self._closed:
                self.gradcam.close()
                self._closed = True

    def __enter__(self):
        self._check_open()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False