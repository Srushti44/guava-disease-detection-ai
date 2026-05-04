"""
src/dataset_scanner.py
──────────────────────
Scans the raw dataset folder structure and builds an index of all images.

Expected input layout:
  data_root/
    fruit/
      fruit_anthracnose/   ← disease label folder
        img001.jpg
        img002.png
        ...
      fruit_healthy/
        ...
    leaf/
      Anthracnose/
        ...

Returns a list of ImageRecord objects (dataclass) with:
  - absolute path to image
  - disease_label (folder name, normalised)
  - plant_part  ("leaf" or "fruit")
"""

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Set

from tqdm import tqdm

logger = logging.getLogger(__name__)


@dataclass
class ImageRecord:
    """Represents a single discovered image in the raw dataset."""
    abs_path: Path
    disease_label: str      # normalised label, e.g. "Anthracnose"
    plant_part: str         # "leaf" or "fruit"
    original_size_bytes: int


def _normalise_label(raw_name: str) -> str:
    """
    Normalise a folder name into a clean disease label.

    Rules:
    - Strip leading 'fruit_' or 'leaf_' prefix if present.
    - Replace underscores with spaces, then title-case each word.
    - Examples:
        'fruit_anthracnose'   → 'Anthracnose'
        'Algal Spot'          → 'Algal Spot'
        'insect_bite'         → 'Insect Bite'
        'Spiraling Whitefly'  → 'Spiraling Whitefly'
        'yld'                 → 'Yld'
    """
    name = raw_name.strip()
    # Remove leading part type prefix
    for prefix in ("fruit_", "leaf_"):
        if name.lower().startswith(prefix):
            name = name[len(prefix):]
            break
    # Normalise underscores and casing
    name = name.replace("_", " ")
    name = " ".join(word.capitalize() for word in name.split())
    return name


def scan_dataset(
    data_root: Path,
    source_dirs: List[str],
    valid_extensions: List[str],
    show_progress: bool = True,
) -> List[ImageRecord]:
    """
    Walk each source_dir under data_root and collect all valid image paths.

    Parameters
    ----------
    data_root : Path
        Root folder of the raw dataset.
    source_dirs : list[str]
        Subdirectory names to scan (e.g. ["fruit", "leaf"]).
    valid_extensions : list[str]
        Lowercase file extensions to accept (e.g. [".jpg", ".jpeg", ".png"]).
    show_progress : bool
        Whether to display a tqdm progress bar.

    Returns
    -------
    list[ImageRecord]
        All discovered images.

    Raises
    ------
    FileNotFoundError
        If data_root does not exist.
    """
    data_root = Path(data_root)
    if not data_root.exists():
        raise FileNotFoundError(f"data_root not found: {data_root}")

    valid_ext: Set[str] = {e.lower() for e in valid_extensions}
    records: List[ImageRecord] = []
    skipped_ext = 0

    for part_name in source_dirs:
        part_dir = data_root / part_name
        if not part_dir.exists():
            logger.warning(f"Source directory not found, skipping: {part_dir}")
            continue

        logger.info(f"Scanning '{part_name}' directory: {part_dir}")

        # Each immediate subdirectory = one disease class
        class_dirs = sorted([
            d for d in part_dir.iterdir()
            if d.is_dir() and not d.name.startswith(".")
        ])

        if not class_dirs:
            logger.warning(f"No class subdirectories found in: {part_dir}")
            continue

        logger.info(f"  Found {len(class_dirs)} class folders in '{part_name}'")

        for class_dir in tqdm(
            class_dirs,
            desc=f"  Scanning {part_name}",
            disable=not show_progress,
            leave=False,
        ):
            label = _normalise_label(class_dir.name)

            # Collect images — only top-level files (flat structure)
            for entry in os.scandir(class_dir):
                if not entry.is_file():
                    continue
                ext = Path(entry.name).suffix.lower()
                if ext not in valid_ext:
                    skipped_ext += 1
                    logger.debug(f"Skipped non-image file: {entry.path}")
                    continue

                records.append(ImageRecord(
                    abs_path=Path(entry.path),
                    disease_label=label,
                    plant_part=part_name,       # "fruit" or "leaf"
                    original_size_bytes=entry.stat().st_size,
                ))

    logger.info(
        f"Scan complete. Found {len(records):,} images across "
        f"{len(set(r.disease_label for r in records))} classes. "
        f"Skipped {skipped_ext} files with unsupported extensions."
    )

    if skipped_ext > 0:
        logger.info(
            f"  Tip: {skipped_ext} files were skipped due to unsupported extensions. "
            "Check that all images have .jpg/.jpeg/.png extensions."
        )

    _log_class_summary(records)
    return records


def _log_class_summary(records: List[ImageRecord]) -> None:
    """Log per-class image counts to INFO."""
    from collections import Counter
    counts = Counter(r.disease_label for r in records)
    logger.info("── Class distribution (raw, before deduplication) ──")
    for label, count in sorted(counts.items(), key=lambda x: -x[1]):
        logger.info(f"  {label:<30s} {count:>6,} images")
