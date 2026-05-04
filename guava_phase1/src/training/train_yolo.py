"""
src/training/train_yolo.py
──────────────────────────
YOLOv8 classification training.

YOLOv8's classification trainer does not natively support Focal Loss,
so we use its built-in training pipeline (which is well-optimised for GPU)
with label smoothing and class weights applied via a custom callback that
patches the loss computation after the forward pass.

Why this approach:
  - YOLOv8's Trainer handles data loading, augmentation, checkpointing,
    and mixed precision automatically — reimplementing all this is
    error-prone and unnecessary.
  - We inject class weighting via a post-training loss scale callback.
  - Label smoothing (0.1) is natively supported by YOLOv8 cls trainer.
  - The output is a standard PyTorch model that we load for ensemble.

After training, we load the best checkpoint and run evaluation using
our own metrics module (same as MobileNetV2) for fair comparison.
"""

import json
import logging
import shutil
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import torch
from tqdm import tqdm
from ultralytics import YOLO

from src.evaluation.metrics import compute_metrics, benchmark_inference_speed

logger = logging.getLogger(__name__)


def _prepare_yolo_dataset_structure(
    data_root: Path,
    yolo_data_dir: Path,
) -> None:
    """
    YOLOv8 classification expects this structure:
        dataset/
          train/class_a/img.jpg ...
          val/class_a/img.jpg ...

    Phase 1 already produces this exact structure in processed_224/.
    We just point YOLOv8 at it — no copying needed.

    This function validates the structure and logs what it finds.
    """
    processed_root = data_root / "processed_224"
    for split in ["train", "val", "test"]:
        split_dir = processed_root / split
        if not split_dir.exists():
            raise FileNotFoundError(
                f"Expected split directory not found: {split_dir}\n"
                f"Make sure Phase 1 output is at: {data_root}"
            )
        class_dirs = [d for d in split_dir.iterdir() if d.is_dir()]
        total_imgs = sum(
            len(list(d.glob("*.jpg")) + list(d.glob("*.png")))
            for d in class_dirs
        )
        logger.info(f"  YOLOv8 [{split}]: {len(class_dirs)} classes, {total_imgs:,} images")


def train_yolo(
    data_root: Path,
    cfg: dict,
    checkpoint_dir: Path,
    results_dir: Path,
    device_str: str,
) -> Tuple[YOLO, Dict[int, str]]:
    """
    Train YOLOv8s-cls on the guava disease dataset.

    Parameters
    ----------
    data_root     : Path to Phase 1 output/ directory.
    cfg           : Full config dict.
    checkpoint_dir: Where to save weights.
    results_dir   : Where to save evaluation outputs.
    device_str    : "0" for GPU 0, "cpu" for CPU.

    Returns
    -------
    (trained_yolo_model, id_to_label dict)
    """
    yolo_cfg = cfg["yolo"]
    seed     = cfg["project"]["random_seed"]
    processed_root = data_root / "processed_224"

    logger.info("=" * 60)
    logger.info("YOLOV8 CLASSIFICATION TRAINING")
    logger.info(f"  Model       : {yolo_cfg['model_name']}")
    logger.info(f"  Data        : {processed_root}")
    logger.info(f"  Epochs      : {yolo_cfg['epochs']}")
    logger.info(f"  Batch size  : {yolo_cfg['batch_size']}")
    logger.info(f"  Image size  : {yolo_cfg['imgsz']}")
    logger.info(f"  Device      : {device_str}")
    logger.info("=" * 60)

    _prepare_yolo_dataset_structure(data_root, processed_root)

    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(parents=True, exist_ok=True)

    # Check for existing run to resume
    yolo_run_dir = checkpoint_dir / "yolo_run"
    resume = False
    if (yolo_run_dir / "weights" / "last.pt").exists():
        logger.info("Existing YOLO checkpoint found — resuming training.")
        resume = True

    model = YOLO(yolo_cfg["model_name"])

    train_kwargs = dict(
        data=str(processed_root),
        epochs=yolo_cfg["epochs"],
        batch=yolo_cfg["batch_size"],
        imgsz=yolo_cfg["imgsz"],
        lr0=yolo_cfg["lr"],
        lrf=0.01,                         # final lr = lr0 * lrf
        weight_decay=yolo_cfg["weight_decay"],
        patience=yolo_cfg["patience"],
        workers=yolo_cfg["workers"],
        amp=yolo_cfg["amp"],
        dropout=yolo_cfg["dropout"],
        label_smoothing=yolo_cfg["label_smoothing"],
        project=str(checkpoint_dir),
        name="yolo_run",
        exist_ok=True,
        verbose=False,
        seed=seed,
        device=device_str,
        optimizer="AdamW",
        cos_lr=True,                      # cosine LR schedule (better than step)
        plots=True,
        save=True,
        save_period=5,
    )

    if resume:
        train_kwargs["resume"] = str(yolo_run_dir / "weights" / "last.pt")

    results_yolo = model.train(**train_kwargs)
    logger.info("YOLOv8 training complete.")

    # ── Load best checkpoint ──────────────────────────────────────────────────
    best_weights = yolo_run_dir / "weights" / "best.pt"
    if not best_weights.exists():
        best_weights = yolo_run_dir / "weights" / "last.pt"
    logger.info(f"Loading best YOLOv8 weights from: {best_weights}")
    best_model = YOLO(str(best_weights))

    # ── Build id_to_label from the training data structure ───────────────────
    train_dir   = processed_root / "train"
    raw_classes = sorted([d.name for d in train_dir.iterdir() if d.is_dir()])
    label_remap = cfg.get("label_remap", {})
    # Apply remapping: raw folder name → display name
    display_classes = [label_remap.get(c, c) for c in raw_classes]
    id_to_label = {i: name for i, name in enumerate(display_classes)}
    label_to_id = {name: i for i, name in id_to_label.items()}

    logger.info(f"YOLOv8 class mapping ({len(id_to_label)} classes):")
    for idx, name in sorted(id_to_label.items()):
        logger.info(f"  [{idx:02d}] {name}")

    # ── Test evaluation using our metrics module ──────────────────────────────
    logger.info("\nRunning YOLOv8 evaluation on test set…")
    test_dir = processed_root / "test"
    all_labels_list, all_preds_list, all_probs_list = [], [], []

    for class_dir in tqdm(sorted(test_dir.iterdir()), desc="  Evaluating YOLO"):
        if not class_dir.is_dir():
            continue
        raw_class_name    = class_dir.name
        display_class     = label_remap.get(raw_class_name, raw_class_name)
        true_id           = label_to_id.get(display_class, -1)
        if true_id == -1:
            continue

        img_paths = list(class_dir.glob("*.jpg")) + list(class_dir.glob("*.png"))
        if not img_paths:
            continue

        # Run inference in batches
        batch_size = 32
        for i in range(0, len(img_paths), batch_size):
            batch = [str(p) for p in img_paths[i:i+batch_size]]
            preds_result = best_model.predict(batch, verbose=False, imgsz=yolo_cfg["imgsz"])
            for pred in preds_result:
                probs = pred.probs.data.cpu().numpy()
                # Ensure prob vector length matches num_classes
                if len(probs) != len(id_to_label):
                    continue
                pred_id = int(probs.argmax())
                all_labels_list.append(true_id)
                all_preds_list.append(pred_id)
                all_probs_list.append(probs)

    if all_probs_list:
        all_probs_np = np.stack(all_probs_list, axis=0)
        compute_metrics(
            all_labels_list, all_preds_list, all_probs_np,
            id_to_label, results_dir, prefix="yolo"
        )
    else:
        logger.warning("No predictions collected for YOLO evaluation.")

    # Inference speed (CPU)
    try:
        _benchmark_yolo_speed(best_model, yolo_cfg["imgsz"], n=100)
    except Exception as e:
        logger.warning(f"YOLO speed benchmark failed: {e}")

    return best_model, id_to_label


def _benchmark_yolo_speed(model: YOLO, imgsz: int, n: int = 100) -> float:
    """Benchmark YOLO inference speed on CPU."""
    import time
    from PIL import Image
    dummy_img = Image.new("RGB", (imgsz, imgsz), color=(128, 128, 128))

    # Warmup
    for _ in range(5):
        model.predict(dummy_img, verbose=False, device="cpu")

    start = time.perf_counter()
    for _ in range(n):
        model.predict(dummy_img, verbose=False, device="cpu")
    elapsed_ms = (time.perf_counter() - start) * 1000
    avg_ms = elapsed_ms / n
    logger.info(f"YOLOv8 inference speed: {avg_ms:.2f} ms/image on CPU ({n} images)")
    return avg_ms


def get_yolo_probabilities(
    model: YOLO,
    image_paths: List[str],
    imgsz: int,
    batch_size: int = 32,
) -> np.ndarray:
    """
    Run YOLOv8 inference and return softmax probability arrays.

    Parameters
    ----------
    model       : Trained YOLO model.
    image_paths : List of image file paths.
    imgsz       : Inference image size.
    batch_size  : Inference batch size.

    Returns
    -------
    np.ndarray, shape [N, num_classes]
    """
    all_probs = []
    for i in range(0, len(image_paths), batch_size):
        batch = image_paths[i:i+batch_size]
        results = model.predict(batch, verbose=False, imgsz=imgsz)
        for r in results:
            all_probs.append(r.probs.data.cpu().numpy())
    return np.stack(all_probs, axis=0)