"""
src/metadata_writer.py
──────────────────────
Writes all output metadata artifacts:
  - labels.csv       : one row per image (real + augmented)
  - class_info.csv   : per-class statistics
  - class_weights.json : loss-function weights keyed by disease label
"""

import json
import logging
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

from src.dataset_scanner import ImageRecord

logger = logging.getLogger(__name__)


def build_label_index(cfg: dict) -> Dict[str, int]:
    """
    Assign a stable integer ID to each disease label.

    We sort alphabetically to ensure the mapping is deterministic across runs,
    regardless of filesystem ordering.

    Returns
    -------
    dict mapping disease_label → disease_id (0-based int)
    """
    # We will call this after collecting all labels; pass in the set of labels.
    # Left as a separate entry point for testability.
    raise NotImplementedError("Call build_label_index_from_records instead.")


def build_label_index_from_records(records: List[ImageRecord]) -> Dict[str, int]:
    labels = sorted(set(r.disease_label for r in records))
    return {label: idx for idx, label in enumerate(labels)}


def write_labels_csv(
    train_records_with_paths: List[Tuple[ImageRecord, Path]],
    val_records_with_paths:   List[Tuple[ImageRecord, Path]],
    test_records_with_paths:  List[Tuple[ImageRecord, Path]],
    aug_meta: List[Tuple[str, str, str, bool]],
    label_index: Dict[str, int],
    output_dir: Path,
    processed_root: Path,
) -> Path:
    """
    Write labels.csv.

    Columns:
      image_path, disease_label, disease_id, plant_part, split, augmented

    ``image_path`` is relative to ``output_dir`` so the CSV is portable.

    Parameters
    ----------
    train/val/test_records_with_paths : list of (ImageRecord, dst_path)
        Real (non-augmented) images for each split.
    aug_meta : list of (path_str, label, plant_part, is_aug)
        Augmented training image metadata from augmentor.
    label_index : dict
        label → integer id
    output_dir : Path
        Root output directory (used to compute relative paths).
    processed_root : Path
        Root of processed images folder.

    Returns
    -------
    Path to the written CSV.
    """
    rows = []

    # Real images
    for split_name, split_data in [
        ("train", train_records_with_paths),
        ("val",   val_records_with_paths),
        ("test",  test_records_with_paths),
    ]:
        for rec, dst_path in split_data:
            try:
                rel_path = dst_path.relative_to(output_dir)
            except ValueError:
                rel_path = dst_path
            rows.append({
                "image_path":    str(rel_path).replace("\\", "/"),
                "disease_label": rec.disease_label,
                "disease_id":    label_index[rec.disease_label],
                "plant_part":    rec.plant_part,
                "split":         split_name,
                "augmented":     False,
            })

    # Augmented training images
    for path_str, label, part, is_aug in aug_meta:
        try:
            rel_path = Path(path_str).relative_to(output_dir)
        except ValueError:
            rel_path = Path(path_str)
        rows.append({
            "image_path":    str(rel_path).replace("\\", "/"),
            "disease_label": label,
            "disease_id":    label_index.get(label, -1),
            "plant_part":    part,
            "split":         "train",
            "augmented":     True,
        })

    df = pd.DataFrame(rows, columns=[
        "image_path", "disease_label", "disease_id",
        "plant_part", "split", "augmented",
    ])
    df = df.sort_values(["split", "disease_label", "image_path"]).reset_index(drop=True)

    out_path = output_dir / "labels.csv"
    df.to_csv(out_path, index=False)
    logger.info(f"labels.csv written → {out_path} ({len(df):,} rows)")
    return out_path


def write_class_info_csv(
    train_records_with_paths: List[Tuple[ImageRecord, Path]],
    val_records_with_paths:   List[Tuple[ImageRecord, Path]],
    test_records_with_paths:  List[Tuple[ImageRecord, Path]],
    aug_meta: List[Tuple[str, str, str, bool]],
    original_counts: Dict[str, int],
    output_dir: Path,
) -> Path:
    """
    Write class_info.csv with per-class statistics.

    Columns:
      disease_label, original_count, train_count (after aug), val_count,
      test_count, augmentation_multiplier
    """
    train_real_cnt = Counter(r.disease_label for r, _ in train_records_with_paths)
    aug_cnt        = Counter(label for _, label, _, _ in aug_meta)
    val_cnt        = Counter(r.disease_label for r, _ in val_records_with_paths)
    test_cnt       = Counter(r.disease_label for r, _ in test_records_with_paths)

    all_labels = sorted(
        set(original_counts)
        | set(train_real_cnt)
        | set(val_cnt)
        | set(test_cnt)
    )

    rows = []
    for label in all_labels:
        orig   = original_counts.get(label, 0)
        train_real = train_real_cnt.get(label, 0)
        aug    = aug_cnt.get(label, 0)
        train_total = train_real + aug
        val    = val_cnt.get(label, 0)
        test   = test_cnt.get(label, 0)
        multiplier = round(aug / max(train_real, 1), 2)
        rows.append({
            "disease_label":           label,
            "original_count":          orig,
            "train_count_real":        train_real,
            "train_count_augmented":   aug,
            "train_count_total":       train_total,
            "val_count":               val,
            "test_count":              test,
            "augmentation_multiplier": multiplier,
        })

    df = pd.DataFrame(rows)
    out_path = output_dir / "class_info.csv"
    df.to_csv(out_path, index=False)
    logger.info(f"class_info.csv written → {out_path}")
    return out_path


def write_class_weights(
    train_records_with_paths: List[Tuple[ImageRecord, Path]],
    aug_meta: List[Tuple[str, str, str, bool]],
    label_index: Dict[str, int],
    output_path: Path,
) -> Dict[str, float]:
    """
    Compute and write class_weights.json.

    Formula (sklearn 'balanced'):
      weight[c] = total_train / (num_classes * count_train[c])

    Weights are computed on TOTAL training counts (real + augmented),
    because that is what the model sees during training.

    Returns
    -------
    dict[label, float]
    """
    train_counts: Counter = Counter(r.disease_label for r, _ in train_records_with_paths)
    aug_counts:   Counter = Counter(label for _, label, _, _ in aug_meta)

    total_by_label: Dict[str, int] = {}
    for label in label_index:
        total_by_label[label] = train_counts.get(label, 0) + aug_counts.get(label, 0)

    total_train = sum(total_by_label.values())
    num_classes = len(label_index)

    weights: Dict[str, float] = {}
    for label, count in total_by_label.items():
        if count == 0:
            logger.warning(f"Class '{label}' has 0 training samples — assigning weight=1.0")
            weights[label] = 1.0
        else:
            weights[label] = round(total_train / (num_classes * count), 6)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(weights, f, indent=2, sort_keys=True)

    logger.info(f"class_weights.json written → {output_path}")
    logger.info("── Class weights ──────────────────────────────")
    for label in sorted(weights):
        logger.info(f"  {label:<30s} {weights[label]:.4f}")

    return weights
