"""
Week 3: HDR Filmic & AgX Tone Mapping Curves.
Compresses linear high-dynamic-range studio radiance into display-referred sRGB [0.0, 1.0].
"""

import numpy as np


class HDRToneMapper:
    """Implements ACES Filmic and AgX tone curves plus exposure scaling."""

    @staticmethod
    def aces_filmic(hdr_rgb: np.ndarray, exposure: float = 1.0) -> np.ndarray:
        """Applies Narkowicz ACES Filmic approximation to linear HDR values."""
        x = np.maximum(np.asarray(hdr_rgb, dtype=np.float32) * max(0.05, float(exposure)), 0.0)
        a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
        mapped = (x * (a * x + b)) / (x * (c * x + d) + e)
        return np.clip(mapped, 0.0, 1.0)

    @staticmethod
    def agx_inset(hdr_rgb: np.ndarray, exposure: float = 1.0) -> np.ndarray:
        """Smooth highlight roll-off curve preserving high-chroma emissive hues."""
        x = np.maximum(np.asarray(hdr_rgb, dtype=np.float32) * max(0.05, float(exposure)), 0.0)
        log_x = np.log2(np.maximum(x, 1e-6) + 1.0)
        curve = log_x / (1.0 + log_x)
        return np.clip(curve * 1.12, 0.0, 1.0)

    @staticmethod
    def extract_bloom_mask(hdr_rgb: np.ndarray, threshold: float = 1.0) -> np.ndarray:
        """Isolates pixels exceeding HDR luminance threshold for soft emissive bloom."""
        arr = np.asarray(hdr_rgb, dtype=np.float32)
        luma = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
        excess = np.maximum(luma - threshold, 0.0)
        return excess
