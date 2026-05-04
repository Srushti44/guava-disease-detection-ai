"""
src/training/ensemble.py
─────────────────────────
Ensemble evaluation: weighted average of YOLOv8 and MobileNetV2 probabilities.

Design rationale:
  YOLOv8-cls is optimised for speed and uses a different backbone (CSPNet)
  than MobileNetV2 (inverted residuals). Their errors are partially
  uncorrelated — ensemble averaging reliably outperforms either model alone
  by 1–3% F1 in plant disease classification tasks.

  We use a simple weighted average (0.5/0.5 default, configurable).
  Learnable ensemble weights (via a small meta-learner) would improve this
  further but require a held-out calibration set — overkill for Phase 2.

Confidence logic:
  - max(ensemble_prob) < invalid_threshold  → INVALID IMAGE
  - max(ensemble_prob) < retake_threshold   → RETAKE (blurry/unclear)
  - max(ensemble_prob) < warning_threshold  → PREDICTION WITH WARNING
  - max(ensemble_prob) >= warning_threshold → CONFIDENT PREDICTION
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
from tqdm import tqdm
from ultralytics import YOLO

from src.evaluation.metrics import compute_metrics

logger = logging.getLogger(__name__)


def ensemble_predict(
    yolo_probs: np.ndarray,
    mobilenet_probs: np.ndarray,
    yolo_weight: float = 0.5,
    mobilenet_weight: float = 0.5,
) -> np.ndarray:
    """
    Compute weighted average ensemble probabilities.

    Parameters
    ----------
    yolo_probs      : [N, C] float32
    mobilenet_probs : [N, C] float32
    yolo_weight     : scalar weight for YOLO
    mobilenet_weight: scalar weight for MobileNet

    Returns
    -------
    ensemble_probs : [N, C] float32, rows sum to 1.0
    """
    assert yolo_probs.shape == mobilenet_probs.shape, (
        f"Shape mismatch: YOLO {yolo_probs.shape} vs MobileNet {mobilenet_probs.shape}"
    )
    total_weight = yolo_weight + mobilenet_weight
    ensemble = (yolo_weight * yolo_probs + mobilenet_weight * mobilenet_probs) / total_weight
    return ensemble.astype(np.float32)


def evaluate_ensemble(
    yolo_model: YOLO,
    mobilenet_model: nn.Module,
    test_loader,
    id_to_label: Dict[int, str],
    cfg: dict,
    device: torch.device,
    results_dir: Path,
) -> Dict:
    """
    Run full ensemble evaluation on the test set.

    Collects predictions from both models, averages probabilities,
    applies confidence thresholds, and computes all metrics.

    Returns
    -------
    dict with ensemble metrics
    """
    yolo_cfg   = cfg["yolo"]
    ens_cfg    = cfg["ensemble"]
    conf_cfg   = cfg["confidence"]
    results_dir.mkdir(parents=True, exist_ok=True)

    mobilenet_model.eval()
    mobilenet_model.to(device)

    all_labels        = []
    yolo_probs_all    = []
    mobilenet_probs_all = []
    image_paths_all   = []

    logger.info("Collecting MobileNetV2 test predictions…")
    with torch.no_grad():
        for images, labels, paths in tqdm(test_loader, desc="  MobileNet inference"):
            images = images.to(device, non_blocking=True)
            logits = mobilenet_model(images)
            probs  = torch.softmax(logits, dim=1).cpu().numpy()
            mobilenet_probs_all.append(probs)
            all_labels.extend(labels.numpy().tolist())
            image_paths_all.extend(paths)

    mobilenet_probs_np = np.concatenate(mobilenet_probs_all, axis=0)

    logger.info("Collecting YOLOv8 test predictions…")
    yolo_probs_list = []
    for path in tqdm(image_paths_all, desc="  YOLO inference"):
        result = yolo_model.predict(
            path, verbose=False, imgsz=yolo_cfg["imgsz"]
        )
        probs = result[0].probs.data.cpu().numpy()
        if len(probs) != len(id_to_label):
            probs = np.ones(len(id_to_label)) / len(id_to_label)
        yolo_probs_list.append(probs)

    yolo_probs_np = np.stack(yolo_probs_list, axis=0)

    # Ensemble
    ensemble_probs = ensemble_predict(
        yolo_probs_np, mobilenet_probs_np,
        ens_cfg["yolo_weight"], ens_cfg["mobilenet_weight"],
    )

    all_preds = ensemble_probs.argmax(axis=1).tolist()
    all_labels_np = np.array(all_labels)

    # Apply confidence thresholds and log coverage stats
    max_probs = ensemble_probs.max(axis=1)
    n = len(max_probs)
    n_invalid = (max_probs < conf_cfg["invalid_threshold"]).sum()
    n_retake  = ((max_probs >= conf_cfg["invalid_threshold"]) &
                 (max_probs <  conf_cfg["retake_threshold"])).sum()
    n_warning = ((max_probs >= conf_cfg["retake_threshold"]) &
                 (max_probs <  conf_cfg["warning_threshold"])).sum()
    n_confident = (max_probs >= conf_cfg["warning_threshold"]).sum()

    logger.info(f"\n── Confidence distribution on test set ({n} images) ──")
    logger.info(f"  Invalid  (<{conf_cfg['invalid_threshold']:.0%}): {n_invalid:>5} ({n_invalid/n*100:.1f}%)")
    logger.info(f"  Retake   (<{conf_cfg['retake_threshold']:.0%}):  {n_retake:>5} ({n_retake/n*100:.1f}%)")
    logger.info(f"  Warning  (<{conf_cfg['warning_threshold']:.0%}):  {n_warning:>5} ({n_warning/n*100:.1f}%)")
    logger.info(f"  Confident (≥{conf_cfg['warning_threshold']:.0%}):  {n_confident:>5} ({n_confident/n*100:.1f}%)")

    # Full metrics
    metrics = compute_metrics(
        all_labels, all_preds, ensemble_probs,
        id_to_label, results_dir, prefix="ensemble"
    )

    # Save per-image predictions for debugging
    _save_predictions_csv(
        image_paths_all, all_labels, all_preds,
        ensemble_probs, id_to_label, conf_cfg, results_dir,
    )

    return metrics


def _save_predictions_csv(
    paths: List[str],
    true_labels: List[int],
    pred_labels: List[int],
    probs: np.ndarray,
    id_to_label: Dict[int, str],
    conf_cfg: dict,
    results_dir: Path,
) -> None:
    """Save per-image prediction details to CSV for error analysis."""
    import csv
    max_probs = probs.max(axis=1)
    rows = []
    for i, (path, true_id, pred_id, max_p) in enumerate(
        zip(paths, true_labels, pred_labels, max_probs)
    ):
        if max_p < conf_cfg["invalid_threshold"]:
            status = "INVALID"
        elif max_p < conf_cfg["retake_threshold"]:
            status = "RETAKE"
        elif max_p < conf_cfg["warning_threshold"]:
            status = "WARNING"
        else:
            status = "CONFIDENT"

        rows.append({
            "image_path":    path,
            "true_label":    id_to_label.get(true_id, str(true_id)),
            "pred_label":    id_to_label.get(pred_id, str(pred_id)),
            "confidence":    round(float(max_p), 4),
            "correct":       true_id == pred_id,
            "status":        status,
        })

    out = results_dir / "ensemble_predictions.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    logger.info(f"Per-image predictions saved → {out}")


def interpret_prediction(
    probs: np.ndarray,
    id_to_label: Dict[int, str],
    conf_cfg: dict,
) -> Dict:
    """
    Interpret a single ensemble probability vector for the farmer app.

    This is the function Phase 3 backend will call for every inference request.

    Returns
    -------
    dict with keys:
      status       : "INVALID" | "RETAKE" | "WARNING" | "CONFIDENT"
      disease      : str (display label) or None
      confidence   : float (0–1)
      top2         : list of {disease, confidence} (always included)
      message      : str (human-readable message for farmer UI)
    """
    max_conf   = float(probs.max())
    top2_idx   = probs.argsort()[::-1][:2]

    top2 = [
        {
            "disease":    id_to_label.get(int(idx), str(idx)),
            "confidence": round(float(probs[idx]), 4),
        }
        for idx in top2_idx
    ]

    if max_conf < conf_cfg["invalid_threshold"]:
        return {
            "status":     "INVALID",
            "disease":    None,
            "confidence": max_conf,
            "top2":       top2,
            "message":    (
                "This does not appear to be a guava leaf or fruit image. "
                "Please take a clear photo of the affected plant part."
            ),
        }
    elif max_conf < conf_cfg["retake_threshold"]:
        return {
            "status":     "RETAKE",
            "disease":    top2[0]["disease"],
            "confidence": max_conf,
            "top2":       top2,
            "message":    (
                "Image is unclear or blurry. "
                "Please retake the photo in good lighting, holding the camera steady."
            ),
        }
    elif max_conf < conf_cfg["warning_threshold"]:
        return {
            "status":     "WARNING",
            "disease":    top2[0]["disease"],
            "confidence": max_conf,
            "top2":       top2,
            "message":    (
                f"Possible {top2[0]['disease']} detected ({max_conf*100:.0f}% confidence). "
                "Consider consulting your local agricultural officer to confirm."
            ),
        }
    else:
        return {
            "status":     "CONFIDENT",
            "disease":    top2[0]["disease"],
            "confidence": max_conf,
            "top2":       top2,
            "message":    (
                f"{top2[0]['disease']} detected with {max_conf*100:.0f}% confidence."
            ),
        }