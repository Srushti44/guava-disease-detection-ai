"""
src/evaluation/metrics.py
─────────────────────────
Production evaluation: classification report, confusion matrix,
confidence calibration, and inference speed benchmark.
"""

import json
import logging
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")  # non-interactive backend for server/Colab
import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    f1_score,
)

logger = logging.getLogger(__name__)


# ── Classification report ─────────────────────────────────────────────────────

def compute_metrics(
    all_labels: List[int],
    all_preds: List[int],
    all_probs: np.ndarray,
    id_to_label: Dict[int, str],
    results_dir: Path,
    prefix: str = "test",
) -> Dict:
    """
    Compute and save full classification metrics.

    Parameters
    ----------
    all_labels : list[int]   Ground-truth class ids.
    all_preds  : list[int]   Predicted class ids.
    all_probs  : np.ndarray  Shape [N, C]. Softmax probabilities.
    id_to_label: dict        {id: display_label}.
    results_dir: Path        Where to save reports and plots.
    prefix     : str         File prefix ("yolo", "mobilenet", "ensemble").

    Returns
    -------
    dict with macro_f1, weighted_f1, accuracy, per_class metrics.
    """
    results_dir.mkdir(parents=True, exist_ok=True)
    target_names = [id_to_label[i] for i in range(len(id_to_label))]

    # ── Core metrics ─────────────────────────────────────────────────────────
    macro_f1    = f1_score(all_labels, all_preds, average="macro",    zero_division=0)
    weighted_f1 = f1_score(all_labels, all_preds, average="weighted", zero_division=0)
    accuracy    = np.mean(np.array(all_labels) == np.array(all_preds))

    report_str = classification_report(
        all_labels, all_preds,
        target_names=target_names,
        zero_division=0,
        digits=4,
    )

    logger.info(f"\n{'='*60}")
    logger.info(f"EVALUATION RESULTS [{prefix.upper()}]")
    logger.info(f"{'='*60}")
    logger.info(f"  Accuracy        : {accuracy*100:.2f}%")
    logger.info(f"  Macro F1        : {macro_f1:.4f}")
    logger.info(f"  Weighted F1     : {weighted_f1:.4f}")
    logger.info(f"\n{report_str}")

    # Save text report
    report_path = results_dir / f"{prefix}_classification_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"Accuracy   : {accuracy*100:.2f}%\n")
        f.write(f"Macro F1   : {macro_f1:.4f}\n")
        f.write(f"Weighted F1: {weighted_f1:.4f}\n\n")
        f.write(report_str)
    logger.info(f"Classification report saved → {report_path}")

    # ── Confidence calibration ────────────────────────────────────────────────
    max_probs  = all_probs.max(axis=1)
    correct    = (np.array(all_labels) == np.array(all_preds)).astype(float)
    avg_conf_correct   = max_probs[correct == 1].mean() if correct.sum() > 0 else 0
    avg_conf_incorrect = max_probs[correct == 0].mean() if (1-correct).sum() > 0 else 0
    logger.info(f"  Avg confidence (correct)  : {avg_conf_correct*100:.1f}%")
    logger.info(f"  Avg confidence (incorrect): {avg_conf_incorrect*100:.1f}%")

    # ── Confusion matrix ──────────────────────────────────────────────────────
    cm = confusion_matrix(all_labels, all_preds)
    _plot_confusion_matrix(cm, target_names, results_dir, prefix)

    # ── Confidence distribution plot ──────────────────────────────────────────
    _plot_confidence_distribution(max_probs, correct, results_dir, prefix)

    results = {
        "prefix":              prefix,
        "accuracy":            float(accuracy),
        "macro_f1":            float(macro_f1),
        "weighted_f1":         float(weighted_f1),
        "avg_conf_correct":    float(avg_conf_correct),
        "avg_conf_incorrect":  float(avg_conf_incorrect),
    }

    json_path = results_dir / f"{prefix}_metrics.json"
    with open(json_path, "w") as f:
        json.dump(results, f, indent=2)

    return results


def _plot_confusion_matrix(
    cm: np.ndarray,
    class_names: List[str],
    results_dir: Path,
    prefix: str,
) -> None:
    """Plot and save a normalised confusion matrix heatmap."""
    cm_norm = cm.astype(float) / (cm.sum(axis=1, keepdims=True) + 1e-8)
    n = len(class_names)
    fig_size = max(12, n * 0.8)

    fig, ax = plt.subplots(figsize=(fig_size, fig_size))
    im = ax.imshow(cm_norm, interpolation="nearest", cmap="Blues", vmin=0, vmax=1)
    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(class_names, rotation=45, ha="right", fontsize=9)
    ax.set_yticklabels(class_names, fontsize=9)
    ax.set_ylabel("True label", fontsize=11)
    ax.set_xlabel("Predicted label", fontsize=11)
    ax.set_title(f"Confusion Matrix – {prefix}", fontsize=13, pad=15)

    # Annotate cells
    thresh = 0.5
    for i in range(n):
        for j in range(n):
            val = cm_norm[i, j]
            ax.text(
                j, i, f"{val:.2f}",
                ha="center", va="center", fontsize=7,
                color="white" if val > thresh else "black",
            )

    plt.tight_layout()
    out = results_dir / f"{prefix}_confusion_matrix.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    logger.info(f"Confusion matrix saved → {out}")


def _plot_confidence_distribution(
    max_probs: np.ndarray,
    correct: np.ndarray,
    results_dir: Path,
    prefix: str,
) -> None:
    """Plot confidence score distributions for correct vs incorrect predictions."""
    fig, ax = plt.subplots(figsize=(8, 4))
    bins = np.linspace(0, 1, 21)
    ax.hist(
        max_probs[correct == 1], bins=bins, alpha=0.6,
        label=f"Correct (n={int(correct.sum())})", color="#2196F3",
    )
    ax.hist(
        max_probs[correct == 0], bins=bins, alpha=0.6,
        label=f"Incorrect (n={int((1-correct).sum())})", color="#F44336",
    )
    ax.axvline(0.30, color="orange", linestyle="--", linewidth=1.5, label="Invalid threshold (0.30)")
    ax.axvline(0.50, color="red",    linestyle="--", linewidth=1.5, label="Retake threshold (0.50)")
    ax.axvline(0.70, color="green",  linestyle="--", linewidth=1.5, label="Confident threshold (0.70)")
    ax.set_xlabel("Max predicted probability", fontsize=11)
    ax.set_ylabel("Count", fontsize=11)
    ax.set_title(f"Confidence Distribution – {prefix}", fontsize=12)
    ax.legend(fontsize=9)
    plt.tight_layout()
    out = results_dir / f"{prefix}_confidence_distribution.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    logger.info(f"Confidence distribution plot saved → {out}")


# ── Training history ──────────────────────────────────────────────────────────

class TrainingLogger:
    """Logs per-epoch train/val metrics to CSV and optionally TensorBoard."""

    def __init__(self, results_dir: Path, model_name: str):
        self.results_dir = results_dir
        self.model_name  = model_name
        self.history: List[Dict] = []
        results_dir.mkdir(parents=True, exist_ok=True)

        # TensorBoard (optional — graceful fallback if not installed)
        self.writer = None
        try:
            from torch.utils.tensorboard import SummaryWriter
            tb_dir = results_dir / "tensorboard" / model_name
            self.writer = SummaryWriter(log_dir=str(tb_dir))
            logger.info(f"TensorBoard logging → {tb_dir}")
        except ImportError:
            logger.info("TensorBoard not available — CSV logging only.")

    def log_epoch(
        self,
        epoch: int,
        train_loss: float,
        train_acc: float,
        val_loss: float,
        val_acc: float,
        lr: float,
    ) -> None:
        row = {
            "epoch": epoch,
            "train_loss": round(train_loss, 6),
            "train_acc":  round(train_acc, 4),
            "val_loss":   round(val_loss, 6),
            "val_acc":    round(val_acc, 4),
            "lr":         lr,
        }
        self.history.append(row)
        self._save_csv()

        if self.writer:
            self.writer.add_scalar("Loss/train", train_loss, epoch)
            self.writer.add_scalar("Loss/val",   val_loss,   epoch)
            self.writer.add_scalar("Acc/train",  train_acc,  epoch)
            self.writer.add_scalar("Acc/val",    val_acc,    epoch)
            self.writer.add_scalar("LR",         lr,         epoch)

        logger.info(
            f"[{self.model_name}] Epoch {epoch:03d} | "
            f"Train Loss {train_loss:.4f} Acc {train_acc*100:.2f}% | "
            f"Val Loss {val_loss:.4f} Acc {val_acc*100:.2f}% | "
            f"LR {lr:.2e}"
        )

    def _save_csv(self) -> None:
        import csv
        csv_path = self.results_dir / f"{self.model_name}_training_history.csv"
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.history[0].keys())
            writer.writeheader()
            writer.writerows(self.history)

    def plot_training_curves(self) -> None:
        if not self.history:
            return
        epochs     = [r["epoch"]     for r in self.history]
        train_loss = [r["train_loss"] for r in self.history]
        val_loss   = [r["val_loss"]   for r in self.history]
        train_acc  = [r["train_acc"]  for r in self.history]
        val_acc    = [r["val_acc"]    for r in self.history]

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        ax1.plot(epochs, train_loss, label="Train", color="#2196F3")
        ax1.plot(epochs, val_loss,   label="Val",   color="#F44336")
        ax1.set_title(f"{self.model_name} – Loss")
        ax1.set_xlabel("Epoch"); ax1.set_ylabel("Loss")
        ax1.legend(); ax1.grid(alpha=0.3)

        ax2.plot(epochs, [a*100 for a in train_acc], label="Train", color="#2196F3")
        ax2.plot(epochs, [a*100 for a in val_acc],   label="Val",   color="#F44336")
        ax2.set_title(f"{self.model_name} – Accuracy")
        ax2.set_xlabel("Epoch"); ax2.set_ylabel("Accuracy (%)")
        ax2.legend(); ax2.grid(alpha=0.3)

        plt.tight_layout()
        out = self.results_dir / f"{self.model_name}_training_curves.png"
        plt.savefig(out, dpi=150, bbox_inches="tight")
        plt.close()
        logger.info(f"Training curves saved → {out}")

    def close(self) -> None:
        if self.writer:
            self.writer.close()


# ── Inference speed benchmark ─────────────────────────────────────────────────

def benchmark_inference_speed(
    model: torch.nn.Module,
    device: torch.device,
    n_images: int = 100,
    image_size: Tuple[int, int] = (224, 224),
) -> float:
    """
    Measure average inference time per image on the given device.

    Returns
    -------
    float : average ms per image
    """
    model.eval()
    dummy = torch.randn(1, 3, *image_size).to(device)

    # Warmup
    with torch.no_grad():
        for _ in range(10):
            _ = model(dummy)

    if device.type == "cuda":
        torch.cuda.synchronize()

    start = time.perf_counter()
    with torch.no_grad():
        for _ in range(n_images):
            _ = model(dummy)
    if device.type == "cuda":
        torch.cuda.synchronize()

    elapsed_ms = (time.perf_counter() - start) * 1000
    avg_ms = elapsed_ms / n_images
    logger.info(f"Inference speed: {avg_ms:.2f} ms/image on {device} ({n_images} images)")
    return avg_ms