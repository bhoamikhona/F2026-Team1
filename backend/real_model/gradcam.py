
"""Single-pass CAM for the approved shared ResNet-50 model."""

import cv2
import numpy as np
import torch
import torch.nn.functional as F
from matplotlib import colormaps


OVERLAY_ALPHA = 0.40
CONDITIONS = ("cataract", "glaucoma")

VALID_ACTIVATION = "Valid"
NO_POSITIVE_ACTIVATION = "No positive activation"


class RealGradCAM:
    """Generate both disease logits and CAMs in one forward pass."""

    def __init__(self, model):
        self.model = model

    def generate(self, image_tensor):
        """Return both raw logits and condition-specific activation maps."""

        if not isinstance(image_tensor, torch.Tensor):
            raise TypeError("Expected a PyTorch image tensor")

        if image_tensor.ndim != 4 or image_tensor.shape[0] != 1:
            raise ValueError(
                "Expected a batch containing exactly one image"
            )

        logits = {}
        cams = {}

        with torch.inference_mode():
            activations = self.model.backbone.features[:8](
                image_tensor
            )

            pooled = torch.flatten(
                self.model.backbone.features[8](activations),
                1,
            )

            for condition, head in (
                ("cataract", self.model.cataract_head),
                ("glaucoma", self.model.glaucoma_head),
            ):
                raw_logit = float(head(pooled).item())

                if not np.isfinite(raw_logit):
                    raise ValueError("Non-finite model output")

                logits[condition] = raw_logit

                raw_cam = torch.einsum(
                    "k,khw->hw",
                    head.weight[0],
                    activations[0],
                )

                # Reject invalid activations before ReLU can mask
                # negative infinity.
                if (
                    raw_cam.numel() == 0
                    or not torch.isfinite(raw_cam).all().item()
                ):
                    cams[condition] = (
                        None,
                        NO_POSITIVE_ACTIVATION,
                    )
                    continue

                cam = torch.relu(raw_cam)

                cam = F.interpolate(
                    cam[None, None],
                    size=image_tensor.shape[-2:],
                    mode="bilinear",
                    align_corners=False,
                )

                cams[condition] = self.normalize_cam(
                    cam[0, 0].cpu().numpy()
                )

        return logits, cams

    @staticmethod
    def normalize_cam(cam):
        """Normalize valid maps and identify invalid activations."""

        if cam.size == 0 or not np.isfinite(cam).all():
            return None, NO_POSITIVE_ACTIVATION

        maximum = float(cam.max())
        minimum = float(cam.min())

        if maximum <= 0.0 or maximum <= minimum:
            return None, NO_POSITIVE_ACTIVATION

        normalized = (cam - minimum) / (maximum - minimum)

        if not np.isfinite(normalized).all():
            return None, NO_POSITIVE_ACTIVATION

        return normalized, VALID_ACTIVATION

    def create_overlay(self, image_bgr, cam):
        """Return a valid 512x512 BGR overlay or None."""

        if (
            not isinstance(image_bgr, np.ndarray)
            or image_bgr.shape != (512, 512, 3)
            or image_bgr.dtype != np.uint8
        ):
            raise ValueError(
                "Expected a 512x512 uint8 BGR image"
            )

        if cam is None:
            return None

        if (
            not isinstance(cam, np.ndarray)
            or cam.shape != (512, 512)
        ):
            raise ValueError("Expected a 512x512 CAM")

        if not np.isfinite(cam).all():
            return None

        if float(cam.max()) <= float(cam.min()):
            return None

        original_rgb = cv2.cvtColor(
            image_bgr,
            cv2.COLOR_BGR2RGB,
        ).astype(np.float32) / 255.0

        heatmap_rgb = colormaps["jet"](cam)[..., :3].astype(
            np.float32
        )

        overlay_rgb = (
            (1.0 - OVERLAY_ALPHA) * original_rgb
            + OVERLAY_ALPHA * heatmap_rgb
        )

        overlay_rgb = np.clip(
            overlay_rgb * 255.0,
            0,
            255,
        ).astype(np.uint8)

        return cv2.cvtColor(
            overlay_rgb,
            cv2.COLOR_RGB2BGR,
        )

    def close(self):
        """Compatibility method; no hooks require cleanup."""
        pass
