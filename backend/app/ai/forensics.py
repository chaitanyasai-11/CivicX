from io import BytesIO
from typing import Any, Dict

import numpy as np
from PIL import Image, ImageStat


def analyze_screen_recapture(image_bytes: bytes) -> Dict[str, Any]:
    """Compute deterministic screen-recapture signals using Pillow and NumPy FFT."""
    warnings: list[str] = []
    try:
        with Image.open(BytesIO(image_bytes)) as source:
            rgb = source.convert("RGB").resize((256, 256), Image.Resampling.BILINEAR)
            array = np.asarray(rgb, dtype=np.float32)
            gray = np.asarray(rgb.convert("L"), dtype=np.float32)
    except Exception:
        return {
            "moire_score": 0.0,
            "moiré_score": 0.0,
            "bezel_score": 0.0,
            "glare_score": 0.0,
            "high_frequency_ratio": 0.0,
            "periodic_peak_ratio": 0.0,
            "luminance_clipping_ratio": 0.0,
            "blue_white_ratio": 0.0,
            "border_dark_ratio": 0.0,
            "warnings": [],
        }

    centered = gray - float(gray.mean())
    spectrum = np.abs(np.fft.fftshift(np.fft.fft2(centered))) ** 2
    yy, xx = np.indices(gray.shape)
    radius = np.sqrt((xx - 128) ** 2 + (yy - 128) ** 2)
    high_frequency = (radius > 55) & (radius < 125)
    high_frequency_ratio = float(spectrum[high_frequency].sum() / max(float(spectrum.sum()), 1.0))

    # Strong isolated FFT peaks indicate regular LCD/OLED pixel or moire periodicity.
    spectrum_without_dc = spectrum.copy()
    spectrum_without_dc[118:138, 118:138] = 0.0
    peak = float(np.max(spectrum_without_dc))
    periodic_peak_ratio = peak / max(float(np.mean(spectrum_without_dc)) * 256.0, 1.0)
    moire_score = min(
        1.0,
        max(0.0, (high_frequency_ratio - 0.10) / 0.22)
        * 0.55
        + max(0.0, (periodic_peak_ratio - 1.5) / 5.0) * 0.45,
    )

    edge_width = 8
    edge_mask = np.zeros((256, 256), dtype=bool)
    edge_mask[:edge_width, :] = True
    edge_mask[-edge_width:, :] = True
    edge_mask[:, :edge_width] = True
    edge_mask[:, -edge_width:] = True
    inner = gray[edge_width:-edge_width, edge_width:-edge_width]
    edge_mean = float(gray[edge_mask].mean())
    inner_mean = float(inner.mean())
    edge_dark_ratio = max(0.0, min(1.0, (inner_mean - edge_mean) / 70.0))
    border_dark_ratio = edge_dark_ratio
    bezel_score = min(1.0, edge_dark_ratio * 1.25)

    bright = gray > 245
    luminance_clipping_ratio = float(bright.mean())
    blue_white = (
        (array[:, :, 2] > 220)
        & (array[:, :, 0] > 180)
        & (array[:, :, 1] > 190)
        & ((array[:, :, 2] - array[:, :, 0]) > 8)
    )
    blue_white_ratio = float(blue_white.mean())
    glare_score = min(
        1.0,
        max(0.0, (luminance_clipping_ratio - 0.035) / 0.14) * 0.55
        + max(0.0, (blue_white_ratio - 0.08) / 0.25) * 0.45,
    )

    if moire_score >= 0.55:
        warnings.append("Periodic pixel-grid or moire energy detected")
    if bezel_score >= 0.55:
        warnings.append("Suspicious dark screen bezel or border detected")
    if glare_score >= 0.55:
        warnings.append("Screen-like specular glare or blue-white clipping detected")

    return {
        "moire_score": round(moire_score, 3),
        "moiré_score": round(moire_score, 3),
        "bezel_score": round(bezel_score, 3),
        "glare_score": round(glare_score, 3),
        "high_frequency_ratio": round(high_frequency_ratio, 3),
        "periodic_peak_ratio": round(periodic_peak_ratio, 3),
        "luminance_clipping_ratio": round(luminance_clipping_ratio, 3),
        "blue_white_ratio": round(blue_white_ratio, 3),
        "border_dark_ratio": round(border_dark_ratio, 3),
        "warnings": warnings,
    }
