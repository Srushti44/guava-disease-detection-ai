"""
run_phase1.py
─────────────
Entry point for Phase 1: Guava Disease Management – Data Preparation.

Usage:
    python run_phase1.py --data_root "D:/guava disease management project/dataset" \
                         --output_dir ./output \
                         --config config/config.yaml

All configuration can be overridden via CLI flags; the YAML config provides
defaults. CLI flags take precedence over YAML values.

Pipeline stages (in order):
  1. Scan raw dataset  → ImageRecord list
  2. Exact dedup       → remove MD5 duplicates
  3. Near dedup        → remove pHash near-duplicates
  4. Stratified split  → train / val / test
  5. Preprocess all    → resize + CLAHE, write to output/processed_224/
  6. Augment training  → generate synthetic minority-class images
  7. Write metadata    → labels.csv, class_info.csv, class_weights.json
"""

import argparse
import logging
import sys
import time
from collections import Counter
from pathlib import Path

# ── Ensure src/ is importable ─────────────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent))

from src.config_loader import load_config, get_num_workers
from src.logger_setup import setup_logging
from src.dataset_scanner import scan_dataset
from src.deduplicator import remove_exact_duplicates, remove_near_duplicates
from src.splitter import stratified_split
from src.preprocessor import preprocess_split
from src.augmentor import augment_training_set
from src.metadata_writer import (
    build_label_index_from_records,
    write_labels_csv,
    write_class_info_csv,
    write_class_weights,
)

logger = logging.getLogger(__name__)


# ── CLI ───────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Phase 1 – Guava Disease Dataset Preparation",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument(
        "--config",
        default="config/config.yaml",
        help="Path to YAML config file.",
    )
    p.add_argument(
        "--data_root",
        default=None,
        help="Override config paths.data_root.",
    )
    p.add_argument(
        "--output_dir",
        default=None,
        help="Override config paths.output_dir.",
    )
    p.add_argument(
        "--num_workers",
        type=int,
        default=None,
        help="Override config performance.num_workers.",
    )
    p.add_argument(
        "--log_level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default=None,
        help="Override config logging.level.",
    )
    p.add_argument(
        "--skip_near_dedup",
        action="store_true",
        help="Skip pHash near-duplicate detection (faster, less thorough).",
    )
    return p.parse_args()


# ── Pipeline ──────────────────────────────────────────────────────────────────

def run_pipeline(args: argparse.Namespace) -> None:
    t_start = time.time()

    # ── Load config ──────────────────────────────────────────────────────────
    cfg = load_config(args.config)

    # Apply CLI overrides
    if args.data_root:
        cfg["paths"]["data_root"] = Path(args.data_root)
    if args.output_dir:
        cfg["paths"]["output_dir"] = Path(args.output_dir)
        cfg["paths"]["processed_root"] = Path(args.output_dir) / cfg["paths"]["processed_dir"]
        cfg["paths"]["class_weights_file"] = (
            Path(args.output_dir) / cfg["class_weights"]["output_file"]
        )
    if args.num_workers is not None:
        cfg["performance"]["num_workers"] = args.num_workers
    if args.log_level is not None:
        cfg["logging"]["level"] = args.log_level

    # ── Setup logging ────────────────────────────────────────────────────────
    logs_dir = Path(cfg["paths"]["logs_dir"])
    setup_logging(
        logs_dir=logs_dir,
        log_filename=cfg["logging"]["file"],
        level=cfg["logging"]["level"],
    )

    logger.info("=" * 70)
    logger.info("PHASE 1 – GUAVA DISEASE MANAGEMENT: DATA PREPARATION")
    logger.info("=" * 70)
    logger.info(f"data_root     : {cfg['paths']['data_root']}")
    logger.info(f"output_dir    : {cfg['paths']['output_dir']}")
    logger.info(f"processed_root: {cfg['paths']['processed_root']}")

    paths = cfg["paths"]
    num_workers = get_num_workers(cfg)
    show_progress = cfg["performance"]["progress_bars"]
    seed = cfg["project"]["random_seed"]

    # Create output directories
    paths["processed_root"].mkdir(parents=True, exist_ok=True)
    paths["output_dir"].mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"Using {num_workers} parallel workers.")

    # ── Stage 1: Scan dataset ─────────────────────────────────────────────────
    logger.info("")
    logger.info("── Stage 1: Scanning raw dataset ────────────────────────────")
    records = scan_dataset(
        data_root=paths["data_root"],
        source_dirs=cfg["dataset"]["source_dirs"],
        valid_extensions=cfg["dataset"]["valid_extensions"],
        show_progress=show_progress,
    )

    if not records:
        logger.error("No images found. Check your data_root and source_dirs config.")
        sys.exit(1)

    original_counts = Counter(r.disease_label for r in records)

    # ── Stage 2: Exact dedup (MD5) ────────────────────────────────────────────
    logger.info("")
    logger.info("── Stage 2: Exact duplicate removal (MD5) ───────────────────")
    records = remove_exact_duplicates(
        records=records,
        num_workers=num_workers,
        show_progress=show_progress,
        log_path=logs_dir / "duplicates_exact.log",
    )

    # ── Stage 3: Near-dedup (pHash) ───────────────────────────────────────────
    if cfg["deduplication"]["near"]["enabled"] and not args.skip_near_dedup:
        logger.info("")
        logger.info("── Stage 3: Near-duplicate removal (pHash) ──────────────────")
        dedup_cfg = cfg["deduplication"]["near"]
        records = remove_near_duplicates(
            records=records,
            hash_size=dedup_cfg["hash_size"],
            hamming_threshold=dedup_cfg["hamming_threshold"],
            num_workers=num_workers,
            show_progress=show_progress,
            log_path=logs_dir / "duplicates_near.log",
        )
    else:
        logger.info("── Stage 3: Near-duplicate detection skipped ────────────────")

    # ── Stage 4: Stratified split ─────────────────────────────────────────────
    logger.info("")
    logger.info("── Stage 4: Stratified train/val/test split ─────────────────")
    split_cfg = cfg["split"]
    train_records, val_records, test_records = stratified_split(
        records=records,
        train_ratio=split_cfg["train_ratio"],
        val_ratio=split_cfg["val_ratio"],
        test_ratio=split_cfg["test_ratio"],
        random_seed=seed,
    )

    # Build label → id mapping (after dedup, before augmentation)
    label_index = build_label_index_from_records(records)
    logger.info(f"Label mapping: {len(label_index)} classes")
    for label, idx in sorted(label_index.items()):
        logger.info(f"  [{idx:02d}] {label}")

    # ── Stage 5: Preprocess all splits ───────────────────────────────────────
    logger.info("")
    logger.info("── Stage 5: Preprocessing images (resize + CLAHE) ───────────")
    corrupt_log = logs_dir / "corrupt_images.log"
    # Clear corrupt log at start so we don't append to a previous run's file
    corrupt_log.write_text("# Corrupt / unreadable images\n", encoding="utf-8")

    train_rp = preprocess_split(
        records=train_records,
        split_name="train",
        processed_root=paths["processed_root"],
        cfg=cfg,
        num_workers=num_workers,
        show_progress=show_progress,
        corrupt_log_path=corrupt_log,
    )
    val_rp = preprocess_split(
        records=val_records,
        split_name="val",
        processed_root=paths["processed_root"],
        cfg=cfg,
        num_workers=num_workers,
        show_progress=show_progress,
        corrupt_log_path=corrupt_log,
    )
    test_rp = preprocess_split(
        records=test_records,
        split_name="test",
        processed_root=paths["processed_root"],
        cfg=cfg,
        num_workers=num_workers,
        show_progress=show_progress,
        corrupt_log_path=corrupt_log,
    )

    # ── Stage 6: Augment training set ────────────────────────────────────────
    logger.info("")
    logger.info("── Stage 6: Augmenting minority training classes ────────────")
    aug_meta = augment_training_set(
        train_records_with_paths=train_rp,
        cfg=cfg,
        num_workers=num_workers,
        show_progress=show_progress,
    )

    # ── Stage 7: Write metadata ───────────────────────────────────────────────
    logger.info("")
    logger.info("── Stage 7: Writing metadata artifacts ──────────────────────")
    write_labels_csv(
        train_records_with_paths=train_rp,
        val_records_with_paths=val_rp,
        test_records_with_paths=test_rp,
        aug_meta=aug_meta,
        label_index=label_index,
        output_dir=paths["output_dir"],
        processed_root=paths["processed_root"],
    )
    write_class_info_csv(
        train_records_with_paths=train_rp,
        val_records_with_paths=val_rp,
        test_records_with_paths=test_rp,
        aug_meta=aug_meta,
        original_counts=original_counts,
        output_dir=paths["output_dir"],
    )
    write_class_weights(
        train_records_with_paths=train_rp,
        aug_meta=aug_meta,
        label_index=label_index,
        output_path=paths["class_weights_file"],
    )

    # ── Done ──────────────────────────────────────────────────────────────────
    elapsed = time.time() - t_start
    logger.info("")
    logger.info("=" * 70)
    logger.info(f"PHASE 1 COMPLETE  –  Total time: {elapsed/60:.1f} minutes")
    logger.info(f"Output: {paths['output_dir']}")
    logger.info("=" * 70)


if __name__ == "__main__":
    args = parse_args()
    try:
        run_pipeline(args)
    except KeyboardInterrupt:
        print("\n[Interrupted by user]")
        sys.exit(130)
    except Exception as exc:
        logging.getLogger(__name__).critical(
            f"Pipeline failed with unhandled exception: {exc}", exc_info=True
        )
        sys.exit(1)
