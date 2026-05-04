"""
src/training/train_mobilenet.py
────────────────────────────────
Production MobileNetV2 training with:
  - Two-phase fine-tuning (freeze backbone → unfreeze all)
  - Focal Loss with class weights
  - AdamW + ReduceLROnPlateau scheduler
  - Early stopping
  - Checkpoint saving and resume
  - AMP (Automatic Mixed Precision) when GPU available
  - Full reproducibility (seeded)
"""

import json
import logging
import os
import random
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
from torch.cuda.amp import GradScaler, autocast
from torch.optim import AdamW
from torch.optim.lr_scheduler import ReduceLROnPlateau
from torch.utils.data import DataLoader
from torchvision import models
from tqdm import tqdm

from src.losses.focal_loss import build_focal_loss
from src.evaluation.metrics import TrainingLogger, compute_metrics, benchmark_inference_speed

logger = logging.getLogger(__name__)


# ── Reproducibility ───────────────────────────────────────────────────────────

def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark     = False


# ── Model builder ─────────────────────────────────────────────────────────────

def build_mobilenet_v2(num_classes: int, dropout: float) -> nn.Module:
    """
    Build MobileNetV2 with custom classification head.

    Architecture change:
      Original: features → AdaptiveAvgPool → Dropout(0.2) → Linear(1280, 1000)
      Ours    : features → AdaptiveAvgPool → Dropout(dropout) → Linear(1280, num_classes)

    We replace only the classifier — all convolutional feature weights
    are kept from ImageNet pretraining.
    """
    model = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.IMAGENET1K_V2)

    # Replace classifier head
    in_features = model.classifier[1].in_features  # 1280
    model.classifier = nn.Sequential(
        nn.Dropout(p=dropout, inplace=False),
        nn.Linear(in_features, num_classes),
    )

    logger.info(
        f"MobileNetV2 built: {in_features} → {num_classes} classes, "
        f"dropout={dropout}"
    )
    return model


def freeze_backbone(model: nn.Module) -> None:
    """Freeze all layers except the classifier head."""
    for name, param in model.named_parameters():
        if "classifier" not in name:
            param.requires_grad = False
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    logger.info(f"Backbone frozen. Trainable parameters: {trainable:,}")


def unfreeze_all(model: nn.Module, lr: float, weight_decay: float) -> AdamW:
    """Unfreeze all layers and return a fresh optimiser."""
    for param in model.parameters():
        param.requires_grad = True
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    logger.info(f"All layers unfrozen. Trainable parameters: {trainable:,}")
    return AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)


# ── Training loop ─────────────────────────────────────────────────────────────

def _run_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    optimizer: Optional[torch.optim.Optimizer],
    device: torch.device,
    scaler: Optional[GradScaler],
    is_train: bool,
) -> Tuple[float, float]:
    """Run one epoch. Returns (avg_loss, accuracy)."""
    model.train() if is_train else model.eval()
    total_loss = 0.0
    correct    = 0
    total      = 0

    with torch.set_grad_enabled(is_train):
        for batch in loader:
            images, labels, _ = batch
            images = images.to(device, non_blocking=True)
            labels = labels.to(device, non_blocking=True)

            if is_train and scaler is not None:
                with autocast():
                    logits = model(images)
                    loss   = criterion(logits, labels)
                optimizer.zero_grad()
                scaler.scale(loss).backward()
                # Gradient clipping prevents exploding gradients during fine-tuning
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
                scaler.step(optimizer)
                scaler.update()
            elif is_train:
                logits = model(images)
                loss   = criterion(logits, labels)
                optimizer.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
                optimizer.step()
            else:
                logits = model(images)
                loss   = criterion(logits, labels)

            total_loss += loss.item() * images.size(0)
            preds       = logits.argmax(dim=1)
            correct    += (preds == labels).sum().item()
            total      += images.size(0)

    return total_loss / total, correct / total


# ── Checkpoint helpers ────────────────────────────────────────────────────────

def save_checkpoint(
    model: nn.Module,
    optimizer: torch.optim.Optimizer,
    epoch: int,
    val_acc: float,
    best_val_acc: float,
    checkpoint_dir: Path,
    is_best: bool,
) -> None:
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    state = {
        "epoch":        epoch,
        "model_state":  model.state_dict(),
        "optim_state":  optimizer.state_dict(),
        "val_acc":      val_acc,
        "best_val_acc": best_val_acc,
    }
    # Always save latest
    torch.save(state, checkpoint_dir / "mobilenet_latest.pt")
    # Save periodic checkpoint every 5 epochs
    if epoch % 5 == 0:
        torch.save(state, checkpoint_dir / f"mobilenet_epoch{epoch:03d}.pt")
    # Save best separately
    if is_best:
        torch.save(state, checkpoint_dir / "mobilenet_best.pt")
        logger.info(f"  ✓ New best model saved (val_acc={val_acc*100:.2f}%)")


def load_checkpoint(
    checkpoint_path: Path,
    model: nn.Module,
    optimizer: Optional[torch.optim.Optimizer],
    device: torch.device,
) -> Tuple[int, float]:
    """Load checkpoint. Returns (start_epoch, best_val_acc)."""
    ckpt = torch.load(checkpoint_path, map_location=device)
    model.load_state_dict(ckpt["model_state"])
    if optimizer and "optim_state" in ckpt:
        optimizer.load_state_dict(ckpt["optim_state"])
    start_epoch   = ckpt["epoch"] + 1
    best_val_acc  = ckpt.get("best_val_acc", 0.0)
    logger.info(
        f"Resumed from {checkpoint_path} "
        f"(epoch={ckpt['epoch']}, best_val_acc={best_val_acc*100:.2f}%)"
    )
    return start_epoch, best_val_acc


# ── Main training entry point ─────────────────────────────────────────────────

def train_mobilenet(
    train_loader: DataLoader,
    val_loader:   DataLoader,
    test_loader:  DataLoader,
    label_to_id:  Dict[str, int],
    id_to_label:  Dict[int, str],
    class_weights: dict,
    cfg: dict,
    device: torch.device,
    checkpoint_dir: Path,
    results_dir: Path,
) -> nn.Module:
    """
    Full two-phase MobileNetV2 training pipeline.

    Phase A (freeze_epochs): Freeze backbone, train head only with high LR.
                             This rapidly adapts the classifier to our classes.
    Phase B (remaining):     Unfreeze all layers, fine-tune end-to-end with low LR.
                             This lets the feature extractor specialise to plant disease.

    Returns the best model (loaded from best checkpoint).
    """
    set_seed(cfg["project"]["random_seed"])
    mn_cfg = cfg["mobilenet"]
    fl_cfg = cfg["focal_loss"]
    num_classes   = len(label_to_id)
    use_amp       = device.type == "cuda"
    scaler        = GradScaler() if use_amp else None

    logger.info("=" * 60)
    logger.info("MOBILENETV2 TRAINING")
    logger.info(f"  Device      : {device}")
    logger.info(f"  Num classes : {num_classes}")
    logger.info(f"  Epochs      : {mn_cfg['epochs']} "
                f"(freeze={mn_cfg['freeze_epochs']})")
    logger.info(f"  Batch size  : {mn_cfg['batch_size']}")
    logger.info(f"  AMP         : {use_amp}")
    logger.info("=" * 60)

    # Build model
    model = build_mobilenet_v2(num_classes, mn_cfg["dropout"])
    model = model.to(device)

    # Focal loss
    criterion = build_focal_loss(
        class_weights=class_weights,
        label_to_id=label_to_id,
        gamma=fl_cfg["gamma"],
        device=device,
    )

    training_logger = TrainingLogger(results_dir, "mobilenet")

    # Check for existing checkpoint to resume
    latest_ckpt = checkpoint_dir / "mobilenet_latest.pt"
    start_epoch   = 1
    best_val_acc  = 0.0
    no_improve    = 0

    # ── Phase A: Freeze backbone ──────────────────────────────────────────────
    freeze_backbone(model)
    optimizer = AdamW(
        filter(lambda p: p.requires_grad, model.parameters()),
        lr=mn_cfg["freeze_lr"],
        weight_decay=mn_cfg["weight_decay"],
    )

    if latest_ckpt.exists():
        start_epoch, best_val_acc = load_checkpoint(latest_ckpt, model, optimizer, device)

    scheduler = ReduceLROnPlateau(
        optimizer, mode="max", patience=5,
        factor=0.5, min_lr=1e-6,
    )

    total_epochs = mn_cfg["epochs"]
    freeze_epochs = mn_cfg["freeze_epochs"]

    for epoch in range(start_epoch, total_epochs + 1):

        # Switch to Phase B: unfreeze backbone after freeze_epochs
        if epoch == freeze_epochs + 1:
            logger.info(f"\n── Phase B: Unfreezing all layers at epoch {epoch} ──")
            optimizer = unfreeze_all(model, mn_cfg["lr"], mn_cfg["weight_decay"])
            scheduler = ReduceLROnPlateau(
                optimizer, mode="max", patience=5,
                factor=0.5, min_lr=1e-7,
            )
            scaler = GradScaler() if use_amp else None

        train_loss, train_acc = _run_epoch(
            model, train_loader, criterion, optimizer, device, scaler, is_train=True
        )
        val_loss, val_acc = _run_epoch(
            model, val_loader, criterion, None, device, None, is_train=False
        )

        current_lr = optimizer.param_groups[0]["lr"]
        training_logger.log_epoch(epoch, train_loss, train_acc, val_loss, val_acc, current_lr)
        scheduler.step(val_acc)

        is_best = val_acc > best_val_acc
        if is_best:
            best_val_acc = val_acc
            no_improve   = 0
        else:
            no_improve += 1

        save_checkpoint(
            model, optimizer, epoch, val_acc,
            best_val_acc, checkpoint_dir, is_best,
        )

        # Early stopping
        if no_improve >= mn_cfg["patience"]:
            logger.info(
                f"Early stopping triggered at epoch {epoch} "
                f"(no improvement for {mn_cfg['patience']} epochs)"
            )
            break

    training_logger.plot_training_curves()
    training_logger.close()

    # Load best model for evaluation
    best_ckpt = checkpoint_dir / "mobilenet_best.pt"
    if best_ckpt.exists():
        load_checkpoint(best_ckpt, model, None, device)
        logger.info(f"Best model loaded from {best_ckpt}")

    # ── Test evaluation ───────────────────────────────────────────────────────
    logger.info("\nRunning MobileNetV2 evaluation on test set…")
    model.eval()
    all_labels, all_preds, all_probs_list = [], [], []

    with torch.no_grad():
        for images, labels, _ in tqdm(test_loader, desc="  Evaluating MobileNetV2"):
            images = images.to(device, non_blocking=True)
            logits = model(images)
            probs  = torch.softmax(logits, dim=1).cpu().numpy()
            preds  = probs.argmax(axis=1)
            all_labels.extend(labels.numpy())
            all_preds.extend(preds)
            all_probs_list.append(probs)

    all_probs = np.concatenate(all_probs_list, axis=0)
    compute_metrics(all_labels, all_preds, all_probs, id_to_label, results_dir, prefix="mobilenet")

    # Inference speed
    benchmark_inference_speed(model, device=torch.device("cpu"))

    return model