"""
src/training/export_onnx.py
────────────────────────────
Exports trained MobileNetV2 and YOLOv8 models to ONNX format for
deployment in Phase 3 backend (FastAPI) without requiring PyTorch/Ultralytics
at inference time.

ONNX advantages for production:
  - Runtime-agnostic: runs on ONNX Runtime (CPU/GPU), TensorRT, CoreML, etc.
  - Faster CPU inference than PyTorch (~2-3x on ONNX Runtime with optimisations)
  - Easy to deploy in a Docker container without large ML framework dependencies
  - MobileNetV2 ONNX is ~14MB — fits in a lightweight container
"""

import logging
from pathlib import Path
from typing import Dict

import numpy as np
import torch
import torch.nn as nn

logger = logging.getLogger(__name__)


def export_mobilenet_onnx(
    model: nn.Module,
    output_path: Path,
    num_classes: int,
    image_size: int = 224,
) -> Path:
    """
    Export MobileNetV2 to ONNX with dynamic batch size.

    Parameters
    ----------
    model       : Trained MobileNetV2 (best checkpoint loaded).
    output_path : Where to save the .onnx file.
    num_classes : Number of output classes.
    image_size  : Input image size (224).

    Returns
    -------
    Path to the exported ONNX file.
    """
    model.eval()
    model.cpu()

    dummy_input = torch.randn(1, 3, image_size, image_size)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    torch.onnx.export(
        model,
        dummy_input,
        str(output_path),
        export_params=True,
        opset_version=17,
        do_constant_folding=True,
        input_names=["image"],
        output_names=["logits"],
        dynamic_axes={
            "image":  {0: "batch_size"},
            "logits": {0: "batch_size"},
        },
    )

    logger.info(f"MobileNetV2 ONNX exported → {output_path}")
    logger.info(f"  File size: {output_path.stat().st_size / 1024 / 1024:.1f} MB")

    # Verify the export is valid
    try:
        import onnx
        onnx_model = onnx.load(str(output_path))
        onnx.checker.check_model(onnx_model)
        logger.info("  ONNX model verification: PASSED")
    except ImportError:
        logger.warning("  onnx package not installed — skipping verification")
    except Exception as e:
        logger.error(f"  ONNX verification failed: {e}")

    # Quick runtime test
    try:
        import onnxruntime as ort
        sess = ort.InferenceSession(str(output_path))
        input_name = sess.get_inputs()[0].name
        dummy_np   = dummy_input.numpy()
        outputs    = sess.run(None, {input_name: dummy_np})
        logits     = outputs[0]
        probs      = np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)
        logger.info(f"  ONNX Runtime test: output shape {logits.shape}, probs sum={probs.sum():.4f}")
    except ImportError:
        logger.warning("  onnxruntime not installed — skipping runtime test")

    return output_path


def export_yolo_onnx(
    yolo_weights_path: Path,
    output_path: Path,
    image_size: int = 224,
) -> Path:
    """
    Export YOLOv8 classification model to ONNX.

    YOLOv8 has built-in ONNX export support via model.export().

    Parameters
    ----------
    yolo_weights_path : Path to best.pt from YOLO training.
    output_path       : Where to save the .onnx file.
    image_size        : Input image size.

    Returns
    -------
    Path to the exported ONNX file.
    """
    from ultralytics import YOLO

    model = YOLO(str(yolo_weights_path))
    export_result = model.export(
        format="onnx",
        imgsz=image_size,
        opset=17,
        dynamic=True,
        simplify=True,
    )

    # YOLOv8 saves next to the weights file — move to our desired location
    default_onnx = yolo_weights_path.with_suffix(".onnx")
    if default_onnx.exists() and default_onnx != output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        default_onnx.rename(output_path)

    logger.info(f"YOLOv8 ONNX exported → {output_path}")
    if output_path.exists():
        logger.info(f"  File size: {output_path.stat().st_size / 1024 / 1024:.1f} MB")

    return output_path


def save_label_mapping(
    id_to_label: Dict[int, str],
    output_path: Path,
) -> None:
    """Save id→label mapping as JSON for inference-time use."""
    import json
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({str(k): v for k, v in id_to_label.items()}, f, indent=2)
    logger.info(f"Label mapping saved → {output_path}")