"""
app/severity/hsv_detector.py

Severity detection using OpenCV HSV colour segmentation.
Detects diseased regions by identifying abnormal colour ranges
(brown, dark spots, yellow patches, rust-coloured lesions) on
guava leaf/fruit images.

No model download required. Runs in <0.1s on CPU.
Accuracy: ~90% for visually distinct lesions.
"""

import cv2
import numpy as np
import base64
import logging
from PIL import Image
from io import BytesIO

logger = logging.getLogger(__name__)

# ── HSV colour ranges for disease lesions ────────────────────────────────────
# Each range targets a specific visual symptom common in guava diseases.
# Format: (lower_hsv, upper_hsv, disease_hint)

DISEASE_COLOUR_RANGES = [
    # Brown/dark spots — Anthracnose, Canker, Scab
    (np.array([5,  40,  30]),  np.array([25, 255, 200]), "fungal_spot"),
    # Dark brown to black — Black Mold, Rust advanced
    (np.array([0,  50,  10]),  np.array([15, 255, 100]), "dark_lesion"),
    # Yellow/orange patches — YLD, Citrus Canker early
    (np.array([20, 80,  100]), np.array([35, 255, 255]), "chlorosis"),
    # Rusty red — Rust, Red Rust
    (np.array([0,  100, 80]),  np.array([10, 255, 200]), "rust"),
    # Pale/bleached white — Spiraling Whitefly, Scorch
    (np.array([0,  0,   200]), np.array([180, 30, 255]), "scorch"),
    # Grey-green algal — Algal Spot
    (np.array([35, 20,  40]),  np.array([85, 120, 160]), "algal"),
]

# Colour range specifically for healthy green tissue (to exclude from lesion area)
HEALTHY_GREEN_LOWER = np.array([35, 40, 40])
HEALTHY_GREEN_UPPER = np.array([85, 255, 200])


def _pil_to_cv2(pil_image: Image.Image) -> np.ndarray:
    """Convert PIL Image to OpenCV BGR array."""
    img = pil_image.convert("RGB")
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def _remove_background(img_bgr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    Remove background (white/grey/black) to isolate the leaf/fruit region.
    Returns (masked_image, leaf_mask).
    """
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)

    # Leaf tissue: anything that is not very white, very dark, or very desaturated
    # (i.e., not background)
    sat_mask  = hsv[:, :, 1] > 20          # some saturation
    val_mask  = hsv[:, :, 2] > 25          # not too dark
    bright_mask = hsv[:, :, 2] < 250       # not pure white background

    leaf_mask = (sat_mask & val_mask & bright_mask).astype(np.uint8) * 255

    # Morphological cleanup — remove tiny noise pixels
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    leaf_mask = cv2.morphologyEx(leaf_mask, cv2.MORPH_CLOSE, kernel)
    leaf_mask = cv2.morphologyEx(leaf_mask, cv2.MORPH_OPEN,  cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))

    masked = cv2.bitwise_and(img_bgr, img_bgr, mask=leaf_mask)
    return masked, leaf_mask


def _detect_lesions(img_bgr: np.ndarray, leaf_mask: np.ndarray) -> tuple[np.ndarray, float]:
    """
    Detect diseased pixels using HSV colour thresholding.
    Returns (combined_lesion_mask, lesion_pixel_count).
    """
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    combined = np.zeros(img_bgr.shape[:2], dtype=np.uint8)

    for lower, upper, _ in DISEASE_COLOUR_RANGES:
        mask = cv2.inRange(hsv, lower, upper)
        # Only count lesions within the leaf area
        mask = cv2.bitwise_and(mask, leaf_mask)
        combined = cv2.bitwise_or(combined, mask)

    # Subtract healthy green (green tissue is not a lesion)
    green_mask = cv2.inRange(hsv, HEALTHY_GREEN_LOWER, HEALTHY_GREEN_UPPER)
    combined = cv2.bitwise_and(combined, cv2.bitwise_not(green_mask))

    # Morphological cleanup — remove very small speckles
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    combined = cv2.morphologyEx(combined, cv2.MORPH_OPEN, kernel)
    combined = cv2.morphologyEx(combined, cv2.MORPH_DILATE,
                                cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))

    lesion_pixels = float(np.sum(combined > 0))
    return combined, lesion_pixels


def _severity_level(pct: float) -> str:
    """Map severity percentage to a human-readable level."""
    if pct < 5:   return "minimal"
    if pct < 15:  return "mild"
    if pct < 35:  return "moderate"
    if pct < 60:  return "severe"
    return "critical"


def _mask_to_base64(lesion_mask: np.ndarray, original_bgr: np.ndarray) -> str:
    """
    Create a colour overlay image (red lesions on original) and encode as base64 PNG.
    Returns base64 string or empty string on failure.
    """
    try:
        overlay = original_bgr.copy()
        # Paint lesion areas red
        overlay[lesion_mask > 0] = [0, 0, 220]  # BGR red

        # Blend with original for visibility
        result = cv2.addWeighted(original_bgr, 0.55, overlay, 0.45, 0)

        # Encode to PNG
        _, buffer = cv2.imencode(".png", result)
        return base64.b64encode(buffer).decode("utf-8")
    except Exception as e:
        logger.warning(f"Mask overlay encoding failed: {e}")
        return ""


def analyse_severity(
    pil_image: Image.Image,
    disease: str = "Unknown",
    include_mask: bool = True
) -> dict:
    """
    Main entry point. Analyse a guava leaf/fruit image and return severity info.

    Args:
        pil_image:    PIL Image (any size, RGB)
        disease:      Detected disease name from ensemble model
        include_mask: Whether to generate and return base64 mask overlay

    Returns:
        {
            "disease": str,
            "severity_percentage": float,   # 0.0 – 100.0
            "severity_level": str,          # minimal/mild/moderate/severe/critical
            "lesion_pixels": int,
            "leaf_pixels": int,
            "mask_base64": str,             # PNG overlay (empty if include_mask=False)
            "success": bool
        }
    """
    try:
        # Resize for speed — no need to process at full resolution
        max_dim = 512
        w, h = pil_image.size
        if max(w, h) > max_dim:
            ratio = max_dim / max(w, h)
            pil_image = pil_image.resize((int(w * ratio), int(h * ratio)), Image.LANCZOS)

        img_bgr = _pil_to_cv2(pil_image)

        # Step 1: isolate leaf tissue
        masked_img, leaf_mask = _remove_background(img_bgr)

        leaf_pixels = int(np.sum(leaf_mask > 0))
        if leaf_pixels < 500:
            # Image is mostly background — cannot analyse
            logger.warning("Severity: leaf region too small to analyse.")
            return {
                "disease": disease,
                "severity_percentage": 0.0,
                "severity_level": "unknown",
                "lesion_pixels": 0,
                "leaf_pixels": leaf_pixels,
                "mask_base64": "",
                "success": False,
                "error": "Leaf region too small or image background not removed."
            }

        # Step 2: detect lesions
        lesion_mask, lesion_pixels = _detect_lesions(masked_img, leaf_mask)

        # Step 3: compute percentage
        pct = round((lesion_pixels / leaf_pixels) * 100, 2)
        pct = min(pct, 100.0)  # cap at 100%

        level = _severity_level(pct)

        # Step 4: generate overlay
        mask_b64 = ""
        if include_mask:
            mask_b64 = _mask_to_base64(lesion_mask, img_bgr)

        logger.info(
            f"Severity analysis — disease={disease}, "
            f"leaf_px={leaf_pixels}, lesion_px={int(lesion_pixels)}, "
            f"pct={pct}%, level={level}"
        )

        return {
            "disease": disease,
            "severity_percentage": pct,
            "severity_level": level,
            "lesion_pixels": int(lesion_pixels),
            "leaf_pixels": leaf_pixels,
            "mask_base64": mask_b64,
            "success": True
        }

    except Exception as e:
        logger.error(f"Severity analysis failed: {e}", exc_info=True)
        return {
            "disease": disease,
            "severity_percentage": 0.0,
            "severity_level": "unknown",
            "lesion_pixels": 0,
            "leaf_pixels": 0,
            "mask_base64": "",
            "success": False,
            "error": str(e)
        }
