"""
src/preprocessor.py
───────────────────
Applies CLAHE and resizes images to the target size, then writes them to the
output folder structure.

Processing pipeline per image:
  1. Read with OpenCV (handles both JPG and PNG).
  2. Convert BGR → RGB (OpenCV reads BGR by default).
  3. Resize to target_size using INTER_AREA (for downscaling) or INTER_LINEAR
     (for upscaling). Most images in the dataset are larger than 224×224,
     so INTER_AREA dominates.
  4. Apply CLAHE to the L channel in LAB colour space (preserves colour
     while enhancing local contrast, proven effective for plant disease imaging).
  5. Convert back to BGR, save as JPEG (quality=95) to the output path.
  6. Log corrupt/unreadable images to logs/corrupt_images.log.

Output path convention:
  output/processed_224/{split}/{disease_label}/{plant_part}_{original_stem}.jpg

Note on normalisation:
  Pixel values are saved as standard uint8 [0, 255]. Normalisation
  (subtract mean, divide by std) is applied at dataloader time during training.
  The normalisation parameters are stored in config.yaml.
"""

import logging
import os
import shutil
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import numpy as np
from tqdm import tqdm

from src.dataset_scanner import ImageRecord

logger = logging.getLogger(__name__)

# Passed to worker processes (must be picklable → use plain types)
_WORKER_CFG: dict = {}


def _init_worker(cfg: dict) -> None:
    """Initialise per-process config (avoids passing large objects repeatedly)."""
    global _WORKER_CFG
    _WORKER_CFG = cfg


def _process_single_image(
    args: Tuple[Path, Path, str],
) -> Tuple[Path, Path, Optional[str]]:
    """
    Worker function: preprocess one image and write to output path.

    Parameters
    ----------
    args : (src_path, dst_path, part_label)

    Returns
    -------
    (src_path, dst_path, error_msg or None)
    """
    src_path, dst_path, _ = args
    cfg = _WORKER_CFG

    target_h, target_w = cfg["target_size"]
    clahe_enabled  = cfg["clahe_enabled"]
    clip_limit     = cfg["clip_limit"]
    tile_grid_size = tuple(cfg["tile_grid_size"])

    try:
        img = cv2.imread(str(src_path), cv2.IMREAD_COLOR)
        if img is None:
            return src_path, dst_path, f"cv2.imread returned None for {src_path}"

        h, w = img.shape[:2]
        # Choose interpolation: AREA for downscale, LINEAR for upscale
        if h > target_h or w > target_w:
            interp = cv2.INTER_AREA
        else:
            interp = cv2.INTER_LINEAR

        img = cv2.resize(img, (target_w, target_h), interpolation=interp)

        if clahe_enabled:
            lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
            l_ch, a_ch, b_ch = cv2.split(lab)
            clahe = cv2.createCLAHE(
                clipLimit=clip_limit,
                tileGridSize=tile_grid_size,
            )
            l_ch = clahe.apply(l_ch)
            lab = cv2.merge([l_ch, a_ch, b_ch])
            img = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

        dst_path.parent.mkdir(parents=True, exist_ok=True)
        success = cv2.imwrite(
            str(dst_path),
            img,
            [cv2.IMWRITE_JPEG_QUALITY, 95],
        )
        if not success:
            return src_path, dst_path, f"cv2.imwrite failed for {dst_path}"

        return src_path, dst_path, None

    except Exception as exc:
        return src_path, dst_path, str(exc)


def build_output_path(
    record: ImageRecord,
    split: str,
    processed_root: Path,
) -> Path:
    """
    Compute the destination path for a preprocessed image.

    Convention:
      processed_root / split / disease_label / plant_part__stem.jpg

    The plant_part is prepended to the stem to avoid collisions when two
    datasets (leaf + fruit) share the same disease label (e.g. "Healthy").
    """
    safe_label = record.disease_label.replace(" ", "_")
    stem = record.abs_path.stem
    filename = f"{record.plant_part}__{stem}.jpg"
    return processed_root / split / safe_label / filename


def preprocess_split(
    records: List[ImageRecord],
    split_name: str,
    processed_root: Path,
    cfg: dict,
    num_workers: int,
    show_progress: bool,
    corrupt_log_path: Path,
) -> List[Tuple[ImageRecord, Path]]:
    """
    Preprocess all images for a given split.

    Parameters
    ----------
    records : list[ImageRecord]
        Images for this split.
    split_name : str
        "train", "val", or "test".
    processed_root : Path
        Root of output folder (e.g., output/processed_224/).
    cfg : dict
        Full config dict.
    num_workers : int
        Parallel workers.
    show_progress : bool
        Show tqdm.
    corrupt_log_path : Path
        Path to corrupt_images.log.

    Returns
    -------
    list of (ImageRecord, dst_path) for successfully processed images.
    """
    pre = cfg["preprocessing"]
    worker_cfg = {
        "target_size":    pre["target_size"],
        "clahe_enabled":  pre["clahe"]["enabled"],
        "clip_limit":     pre["clahe"]["clip_limit"],
        "tile_grid_size": pre["clahe"]["tile_grid_size"],
    }

    args_list = [
        (r.abs_path, build_output_path(r, split_name, processed_root), split_name)
        for r in records
    ]

    corrupt: List[str] = []
    results: List[Tuple[ImageRecord, Path]] = []
    path_to_record = {r.abs_path: r for r in records}

    with ProcessPoolExecutor(
        max_workers=num_workers,
        initializer=_init_worker,
        initargs=(worker_cfg,),
    ) as executor:
        futures = {
            executor.submit(_process_single_image, args): args
            for args in args_list
        }
        for future in tqdm(
            as_completed(futures),
            total=len(args_list),
            desc=f"  Preprocessing [{split_name}]",
            disable=not show_progress,
        ):
            src_path, dst_path, error = future.result()
            if error:
                logger.debug(f"Corrupt/failed: {src_path} — {error}")
                corrupt.append(f"{src_path}\t{error}")
            else:
                record = path_to_record[src_path]
                results.append((record, dst_path))

    # Append to corrupt log (don't overwrite; multiple splits share the file)
    if corrupt:
        corrupt_log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(corrupt_log_path, "a", encoding="utf-8") as f:
            for line in corrupt:
                f.write(line + "\n")
        logger.warning(
            f"[{split_name}] {len(corrupt)} images failed preprocessing. "
            f"See {corrupt_log_path}"
        )

    logger.info(
        f"[{split_name}] Preprocessed {len(results):,} / {len(records):,} images."
    )
    return results
