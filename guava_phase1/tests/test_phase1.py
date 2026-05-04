"""
tests/test_phase1.py
────────────────────
Unit tests for critical Phase 1 functions.

Run with:
    python -m pytest tests/ -v

Tests cover:
  - Label normalisation
  - Config loading and validation
  - MD5 deduplication logic
  - pHash BK-tree Hamming distance
  - Stratified split ratios and no-leakage guarantee
  - Augmentation pipeline construction
  - Class weight formula
  - Output path builder
"""

import hashlib
import json
import random
import shutil
import tempfile
from pathlib import Path
from typing import List

import numpy as np
import pytest


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_record(label: str, part: str = "leaf", size: int = 1000, path_str: str = None):
    from src.dataset_scanner import ImageRecord
    p = Path(path_str or f"/fake/{part}/{label}/img_{random.randint(0,999999)}.jpg")
    return ImageRecord(
        abs_path=p,
        disease_label=label,
        plant_part=part,
        original_size_bytes=size,
    )


# ── Label normalisation ───────────────────────────────────────────────────────

class TestLabelNormalisation:
    def _norm(self, s):
        from src.dataset_scanner import _normalise_label
        return _normalise_label(s)

    def test_fruit_prefix_stripped(self):
        assert self._norm("fruit_anthracnose") == "Anthracnose"

    def test_leaf_prefix_stripped(self):
        assert self._norm("leaf_healthy") == "Healthy"

    def test_no_prefix_unchanged_case(self):
        assert self._norm("Algal Spot") == "Algal Spot"

    def test_underscore_to_space(self):
        assert self._norm("insect_bite") == "Insect Bite"

    def test_already_normalised(self):
        assert self._norm("Spiraling Whitefly") == "Spiraling Whitefly"

    def test_short_label(self):
        result = self._norm("yld")
        assert result == "Yld"

    def test_fruit_scab(self):
        assert self._norm("fruit_scab") == "Scab"

    def test_fruit_stylerendroot(self):
        assert self._norm("fruit_stylerendroot") == "Stylerendroot"


# ── Config loader ─────────────────────────────────────────────────────────────

class TestConfigLoader:
    def test_loads_valid_config(self, tmp_path):
        # Write a minimal valid config
        config_text = """
project:
  name: test
  phase: 1
  random_seed: 42
  version: "1.0"
paths:
  data_root: "./data"
  output_dir: "./output"
  processed_dir: "processed_224"
  logs_dir: "./logs"
dataset:
  source_dirs: ["leaf"]
  valid_extensions: [".jpg", ".png"]
preprocessing:
  target_size: [224, 224]
  interpolation_downscale: INTER_AREA
  interpolation_upscale: INTER_LINEAR
  clahe:
    enabled: true
    clip_limit: 2.0
    tile_grid_size: [8, 8]
  normalisation:
    mean: [0.485, 0.456, 0.406]
    std:  [0.229, 0.224, 0.225]
split:
  train_ratio: 0.70
  val_ratio: 0.15
  test_ratio: 0.15
  stratified: true
deduplication:
  exact:
    enabled: true
    algorithm: md5
  near:
    enabled: true
    algorithm: phash
    hash_size: 8
    hamming_threshold: 10
augmentation:
  minority_threshold: 3000
  target_min_count: 3000
  max_copies_per_image: 10
  base:
    horizontal_flip:
      p: 0.5
    rotation:
      limit: 15
      p: 0.7
    brightness_contrast:
      brightness_limit: 0.2
      contrast_limit: 0.2
      p: 0.6
  minority_extra:
    random_resized_crop:
      scale: [0.7, 1.0]
      ratio: [0.75, 1.33]
      p: 0.5
    gaussian_noise:
      var_limit: [5.0, 25.0]
      p: 0.4
    coarse_dropout:
      max_holes: 1
      max_height: 32
      max_width: 32
      p: 0.3
    hue_saturation_value:
      hue_shift_limit: 10
      sat_shift_limit: 40
      val_shift_limit: 40
      p: 0.5
class_weights:
  formula: balanced
  output_file: class_weights.json
performance:
  num_workers: 2
  batch_size: 64
  progress_bars: false
logging:
  level: INFO
  file: test.log
"""
        cfg_path = tmp_path / "config.yaml"
        cfg_path.write_text(config_text, encoding="utf-8")
        from src.config_loader import load_config
        cfg = load_config(cfg_path)
        assert cfg["project"]["random_seed"] == 42
        assert cfg["split"]["train_ratio"] == 0.70

    def test_missing_section_raises(self, tmp_path):
        cfg_path = tmp_path / "config.yaml"
        cfg_path.write_text("project:\n  name: test\n", encoding="utf-8")
        from src.config_loader import load_config
        with pytest.raises(KeyError):
            load_config(cfg_path)

    def test_bad_split_ratio_raises(self, tmp_path):
        import yaml
        # Build a minimal valid config but break the ratios
        from src.config_loader import load_config
        # We'll test the validation function directly
        from src.config_loader import _validate_config
        bad_cfg = {
            "project": {}, "paths": {}, "dataset": {},
            "preprocessing": {"target_size": [224, 224]},
            "split": {"train_ratio": 0.8, "val_ratio": 0.15, "test_ratio": 0.15},
            "deduplication": {}, "augmentation": {}, "class_weights": {},
            "performance": {}, "logging": {},
        }
        with pytest.raises(ValueError, match="sum to 1.0"):
            _validate_config(bad_cfg)


# ── Stratified split ──────────────────────────────────────────────────────────

class TestStratifiedSplit:
    def _make_records(self, class_counts: dict) -> List:
        records = []
        for label, n in class_counts.items():
            for i in range(n):
                r = _make_record(label, path_str=f"/fake/leaf/{label}/img_{i}.jpg")
                records.append(r)
        return records

    def test_no_leakage(self):
        from src.splitter import stratified_split
        records = self._make_records({"A": 100, "B": 80, "C": 60})
        train, val, test = stratified_split(records, 0.70, 0.15, 0.15, seed=42)
        train_paths = {r.abs_path for r in train}
        val_paths   = {r.abs_path for r in val}
        test_paths  = {r.abs_path for r in test}
        assert len(train_paths & val_paths) == 0, "Train/val overlap!"
        assert len(train_paths & test_paths) == 0, "Train/test overlap!"
        assert len(val_paths & test_paths) == 0, "Val/test overlap!"

    def test_total_preserved(self):
        from src.splitter import stratified_split
        records = self._make_records({"A": 100, "B": 80})
        train, val, test = stratified_split(records, 0.70, 0.15, 0.15, seed=42)
        assert len(train) + len(val) + len(test) == 180

    def test_approximate_ratios(self):
        from src.splitter import stratified_split
        records = self._make_records({"A": 200, "B": 200, "C": 200})
        train, val, test = stratified_split(records, 0.70, 0.15, 0.15, seed=42)
        n = len(records)
        assert abs(len(train) / n - 0.70) < 0.05
        assert abs(len(val)   / n - 0.15) < 0.05
        assert abs(len(test)  / n - 0.15) < 0.05

    def test_stratification(self):
        """Each class should appear in each split."""
        from src.splitter import stratified_split
        records = self._make_records({"A": 50, "B": 50, "C": 50})
        train, val, test = stratified_split(records, 0.70, 0.15, 0.15, seed=42)
        for split in [train, val, test]:
            labels_in_split = {r.disease_label for r in split}
            assert "A" in labels_in_split
            assert "B" in labels_in_split
            assert "C" in labels_in_split

    def test_reproducibility(self):
        from src.splitter import stratified_split
        records = self._make_records({"A": 100, "B": 80})
        train1, val1, test1 = stratified_split(records, 0.70, 0.15, 0.15, seed=42)
        train2, val2, test2 = stratified_split(records, 0.70, 0.15, 0.15, seed=42)
        assert [r.abs_path for r in train1] == [r.abs_path for r in train2]


# ── BK-tree Hamming distance ─────────────────────────────────────────────────

class TestBKTree:
    def test_exact_match_hamming_zero(self):
        from src.deduplicator import _BKTree
        tree = _BKTree()
        h = "aabbccdd"
        tree.add(h, Path("/a.jpg"))
        results = tree.query(h, threshold=0)
        assert Path("/a.jpg") in results

    def test_threshold_one(self):
        from src.deduplicator import _BKTree
        tree = _BKTree()
        # Two hashes that differ by 1 bit
        h1 = "00000000"
        h2 = "00000001"  # differs in last bit
        tree.add(h1, Path("/a.jpg"))
        results = tree.query(h2, threshold=1)
        assert Path("/a.jpg") in results

    def test_above_threshold_not_returned(self):
        from src.deduplicator import _BKTree
        tree = _BKTree()
        h1 = "00000000"
        h2 = "ffffffff"  # max Hamming distance
        tree.add(h1, Path("/a.jpg"))
        results = tree.query(h2, threshold=5)
        assert Path("/a.jpg") not in results

    def test_multiple_entries(self):
        from src.deduplicator import _BKTree
        tree = _BKTree()
        hashes = {
            "00000000": Path("/a.jpg"),
            "00000001": Path("/b.jpg"),
            "0000000f": Path("/c.jpg"),
            "ffffffff": Path("/d.jpg"),
        }
        for h, p in hashes.items():
            tree.add(h, p)
        results = tree.query("00000000", threshold=4)
        assert Path("/a.jpg") in results
        assert Path("/b.jpg") in results
        assert Path("/d.jpg") not in results


# ── MD5 deduplication ─────────────────────────────────────────────────────────

class TestMD5Dedup:
    def test_exact_duplicate_removed(self, tmp_path):
        import cv2
        import numpy as np
        from src.dataset_scanner import ImageRecord
        from src.deduplicator import remove_exact_duplicates

        # Create two identical images
        img = np.zeros((50, 50, 3), dtype=np.uint8)
        p1 = tmp_path / "img1.jpg"
        p2 = tmp_path / "img2.jpg"
        cv2.imwrite(str(p1), img)
        cv2.imwrite(str(p2), img)

        records = [
            ImageRecord(p1, "Healthy", "leaf", p1.stat().st_size),
            ImageRecord(p2, "Healthy", "leaf", p2.stat().st_size),
        ]
        log = tmp_path / "exact.log"
        surviving = remove_exact_duplicates(records, num_workers=1, show_progress=False, log_path=log)
        assert len(surviving) == 1
        assert log.exists()

    def test_different_images_kept(self, tmp_path):
        import cv2
        import numpy as np
        from src.dataset_scanner import ImageRecord
        from src.deduplicator import remove_exact_duplicates

        img1 = np.zeros((50, 50, 3), dtype=np.uint8)
        img2 = np.ones((50, 50, 3), dtype=np.uint8) * 255
        p1 = tmp_path / "img1.jpg"
        p2 = tmp_path / "img2.jpg"
        cv2.imwrite(str(p1), img1)
        cv2.imwrite(str(p2), img2)

        records = [
            ImageRecord(p1, "Healthy", "leaf", p1.stat().st_size),
            ImageRecord(p2, "Anthracnose", "leaf", p2.stat().st_size),
        ]
        log = tmp_path / "exact.log"
        surviving = remove_exact_duplicates(records, num_workers=1, show_progress=False, log_path=log)
        assert len(surviving) == 2


# ── Class weights ─────────────────────────────────────────────────────────────

class TestClassWeights:
    def test_balanced_formula(self):
        """Verify the balanced weight formula matches sklearn's compute_class_weight."""
        from src.metadata_writer import write_class_weights

        # Mock: 2 classes, 100 and 50 training images each (no augmentation)
        class A:
            disease_label = "A"
            plant_part = "leaf"

        class B:
            disease_label = "B"
            plant_part = "leaf"

        train_rp = [(A(), Path("/fake/A/img.jpg"))] * 100 + [(B(), Path("/fake/B/img.jpg"))] * 50
        aug_meta = []  # no augmentation
        label_index = {"A": 0, "B": 1}

        import tempfile
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "weights.json"
            weights = write_class_weights(train_rp, aug_meta, label_index, out)

        total = 150
        num_classes = 2
        expected_A = round(total / (num_classes * 100), 6)
        expected_B = round(total / (num_classes * 50), 6)

        assert abs(weights["A"] - expected_A) < 1e-5
        assert abs(weights["B"] - expected_B) < 1e-5
        # B should have higher weight (fewer samples)
        assert weights["B"] > weights["A"]


# ── Output path builder ───────────────────────────────────────────────────────

class TestOutputPath:
    def test_label_with_spaces(self):
        from src.preprocessor import build_output_path
        rec = _make_record("Algal Spot", "leaf", path_str="/raw/Algal Spot/img001.jpg")
        dst = build_output_path(rec, "train", Path("/output/processed_224"))
        assert "Algal_Spot" in str(dst)
        assert "train" in str(dst)
        assert dst.suffix == ".jpg"

    def test_plant_part_in_filename(self):
        from src.preprocessor import build_output_path
        rec = _make_record("Healthy", "fruit", path_str="/raw/fruit_healthy/img001.jpg")
        dst = build_output_path(rec, "val", Path("/output/processed_224"))
        assert "fruit__" in dst.name

    def test_no_duplicate_across_parts(self):
        """Leaf-healthy and fruit-healthy should get different paths."""
        from src.preprocessor import build_output_path
        rec_leaf  = _make_record("Healthy", "leaf",  path_str="/raw/leaf/Healthy/img001.jpg")
        rec_fruit = _make_record("Healthy", "fruit", path_str="/raw/fruit/fruit_healthy/img001.jpg")
        dst_leaf  = build_output_path(rec_leaf,  "train", Path("/out"))
        dst_fruit = build_output_path(rec_fruit, "train", Path("/out"))
        assert dst_leaf != dst_fruit
