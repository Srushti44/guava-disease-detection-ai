"""
src/config_loader.py
────────────────────
Loads and validates the YAML configuration file.
Provides a typed dataclass-like interface via SimpleNamespace.
"""

import yaml
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def load_config(config_path: str | Path) -> dict:
    """
    Load YAML config from disk, resolve relative paths, validate required keys.

    Parameters
    ----------
    config_path : str | Path
        Path to the config.yaml file.

    Returns
    -------
    dict
        Validated configuration dictionary.

    Raises
    ------
    FileNotFoundError
        If the config file does not exist.
    KeyError
        If required config sections are missing.
    """
    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    if cfg is None:
        raise ValueError(f"Config file is empty: {config_path}")

    _validate_config(cfg)
    cfg = _resolve_paths(cfg, config_path.parent)

    logger.info(f"Configuration loaded from: {config_path}")
    return cfg


def _validate_config(cfg: dict) -> None:
    """Ensure required top-level sections exist."""
    required_sections = [
        "project", "paths", "dataset", "preprocessing",
        "split", "deduplication", "augmentation", "class_weights",
        "performance", "logging"
    ]
    for section in required_sections:
        if section not in cfg:
            raise KeyError(f"Missing required config section: '{section}'")

    # Validate split ratios sum to 1.0
    split = cfg["split"]
    total = split["train_ratio"] + split["val_ratio"] + split["test_ratio"]
    if abs(total - 1.0) > 1e-6:
        raise ValueError(
            f"Split ratios must sum to 1.0, got: {total:.4f} "
            f"(train={split['train_ratio']}, val={split['val_ratio']}, "
            f"test={split['test_ratio']})"
        )

    # Validate target size
    size = cfg["preprocessing"]["target_size"]
    if len(size) != 2 or any(s <= 0 for s in size):
        raise ValueError(f"preprocessing.target_size must be [H, W] with positive values, got: {size}")

    logger.debug("Configuration validation passed.")


def _resolve_paths(cfg: dict, config_dir: Path) -> dict:
    """
    Convert relative paths in cfg['paths'] to absolute paths,
    anchored at the directory that contains config.yaml.
    User-supplied data_root is kept as-is if already absolute.
    """
    paths = cfg["paths"]

    data_root = Path(paths["data_root"])
    if not data_root.is_absolute():
        data_root = (config_dir / data_root).resolve()
    paths["data_root"] = data_root

    output_dir = Path(paths["output_dir"])
    if not output_dir.is_absolute():
        output_dir = (config_dir / output_dir).resolve()
    paths["output_dir"] = output_dir

    logs_dir = Path(paths["logs_dir"])
    if not logs_dir.is_absolute():
        logs_dir = (config_dir / logs_dir).resolve()
    paths["logs_dir"] = logs_dir

    # Derived paths (computed, not stored in YAML)
    paths["processed_root"] = output_dir / paths["processed_dir"]
    paths["class_weights_file"] = output_dir / cfg["class_weights"]["output_file"]

    cfg["paths"] = paths
    return cfg


def get_num_workers(cfg: dict) -> int:
    """Return effective number of parallel workers."""
    n = cfg["performance"]["num_workers"]
    if n is None:
        import multiprocessing
        n = max(1, multiprocessing.cpu_count() - 1)
    return int(n)
