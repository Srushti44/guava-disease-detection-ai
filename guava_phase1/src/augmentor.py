"""
src/augmentor.py
────────────────
Generates augmented copies of training images to balance minority classes.

Design decisions (see DESIGN.md for full rationale):

1. OFFLINE augmentation:
   We physically write augmented images to disk (not online/on-the-fly).
   This simplifies Phase 2 dataloader code: it only needs to read files,
   no special augmentation logic needed at training time.
   Trade-off: more disk space. At 224×224 JPEG/95, each image ≈ 15–25 KB.
   Generating 2000 extra images per class ≈ 30–50 MB per class. Acceptable.

2. Target count = 3000 training images per class (configurable).
   Industry practice for transfer-learning with pre-trained CNNs:
   ~2000–5000 images per class are sufficient when fine-tuning ImageNet weights.
   Below 2000, validation metrics become noisy; above 5000, diminishing returns
   for minority classes without genuine data collection.

3. Two-tier augmentation:
   - BASE: applied to all classes (flip, rotation, brightness/contrast).
     These simulate real-world variability (phone orientation, lighting).
   - EXTRA: applied only to minority classes (zoom, noise, cutout, colour jitter).
     Cutout forces the model to use distributed features, not single lesion spots.
     Colour jitter helps with different phone sensors and lighting conditions.

4. Augmented image naming:
   aug_{n:04d}__{original_stem}.jpg
   The original stem is preserved so the source image can be traced.
"""

import logging
import random
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import albumentations as A
import cv2
import numpy as np
from tqdm import tqdm

from src.dataset_scanner import ImageRecord

logger = logging.getLogger(__name__)


# ── Augmentation pipeline builders ──────────────────────────────────────────

def _build_base_pipeline(aug_cfg: dict) -> A.Compose:
    """Build the base augmentation pipeline (applied to all classes)."""
    base = aug_cfg["base"]
    return A.Compose([
        A.HorizontalFlip(p=base["horizontal_flip"]["p"]),
        A.Rotate(
            limit=base["rotation"]["limit"],
            p=base["rotation"]["p"],
            border_mode=cv2.BORDER_REFLECT_101,
        ),
        A.RandomBrightnessContrast(
            brightness_limit=base["brightness_contrast"]["brightness_limit"],
            contrast_limit=base["brightness_contrast"]["contrast_limit"],
            p=base["brightness_contrast"]["p"],
        ),
    ])


def _build_minority_pipeline(aug_cfg: dict) -> A.Compose:
    """Build the extended pipeline (applied to minority classes, stacked on base)."""
    base = aug_cfg["base"]
    extra = aug_cfg["minority_extra"]
    return A.Compose([
        # Base transforms
        A.HorizontalFlip(p=base["horizontal_flip"]["p"]),
        A.Rotate(
            limit=base["rotation"]["limit"],
            p=base["rotation"]["p"],
            border_mode=cv2.BORDER_REFLECT_101,
        ),
        A.RandomBrightnessContrast(
            brightness_limit=base["brightness_contrast"]["brightness_limit"],
            contrast_limit=base["brightness_contrast"]["contrast_limit"],
            p=base["brightness_contrast"]["p"],
        ),
        # Extra transforms for minority classes
        A.RandomResizedCrop(
            size=(224, 224),
            scale=extra["random_resized_crop"]["scale"],
            ratio=extra["random_resized_crop"]["ratio"],
            p=extra["random_resized_crop"]["p"],
        ),
        A.GaussNoise(
            var_limit=extra["gaussian_noise"]["var_limit"],
            p=extra["gaussian_noise"]["p"],
        ),
        A.CoarseDropout(
            max_holes=extra["coarse_dropout"]["max_holes"],
            max_height=extra["coarse_dropout"]["max_height"],
            max_width=extra["coarse_dropout"]["max_width"],
            fill_value=0,
            p=extra["coarse_dropout"]["p"],
        ),
        A.HueSaturationValue(
            hue_shift_limit=extra["hue_saturation_value"]["hue_shift_limit"],
            sat_shift_limit=extra["hue_saturation_value"]["sat_shift_limit"],
            val_shift_limit=extra["hue_saturation_value"]["val_shift_limit"],
            p=extra["hue_saturation_value"]["p"],
        ),
    ])


# ── Worker state (process-local) ─────────────────────────────────────────────

_WORKER_STATE: dict = {}


def _init_aug_worker(aug_cfg: dict, seed: int) -> None:
    global _WORKER_STATE
    _WORKER_STATE["base_pipeline"]     = _build_base_pipeline(aug_cfg)
    _WORKER_STATE["minority_pipeline"] = _build_minority_pipeline(aug_cfg)
    random.seed(seed)
    np.random.seed(seed)


def _generate_augmented_image(
    args: Tuple[Path, Path, bool],
) -> Tuple[Path, Optional[str]]:
    """
    Worker: read one source image, apply augmentation, write to dst_path.

    Parameters
    ----------
    args : (src_path, dst_path, is_minority)

    Returns
    -------
    (dst_path, error_msg or None)
    """
    src_path, dst_path, is_minority = args
    try:
        img_bgr = cv2.imread(str(src_path), cv2.IMREAD_COLOR)
        if img_bgr is None:
            return dst_path, f"Cannot read {src_path}"

        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

        if is_minority:
            pipeline = _WORKER_STATE["minority_pipeline"]
        else:
            pipeline = _WORKER_STATE["base_pipeline"]

        augmented = pipeline(image=img_rgb)["image"]
        out_bgr = cv2.cvtColor(augmented, cv2.COLOR_RGB2BGR)

        dst_path.parent.mkdir(parents=True, exist_ok=True)
        success = cv2.imwrite(
            str(dst_path),
            out_bgr,
            [cv2.IMWRITE_JPEG_QUALITY, 95],
        )
        if not success:
            return dst_path, f"imwrite failed for {dst_path}"
        return dst_path, None
    except Exception as exc:
        return dst_path, str(exc)


# ── Main augmentation entry point ────────────────────────────────────────────

def augment_training_set(
    train_records_with_paths: List[Tuple[ImageRecord, Path]],
    cfg: dict,
    num_workers: int,
    show_progress: bool,
) -> List[Tuple[str, str, str, bool]]:
    """
    Generate augmented images for the training set to balance minority classes.

    Parameters
    ----------
    train_records_with_paths : list of (ImageRecord, dst_path)
        Training images and their preprocessed destination paths.
    cfg : dict
        Full config dict.
    num_workers : int
        Parallel workers.
    show_progress : bool
        Show tqdm bar.

    Returns
    -------
    list of (image_path_str, disease_label, plant_part, augmented_flag)
        Augmented image entries ready to be appended to labels.csv.
    """
    aug_cfg = cfg["augmentation"]
    minority_threshold = aug_cfg["minority_threshold"]
    target_min_count   = aug_cfg["target_min_count"]
    max_copies         = aug_cfg["max_copies_per_image"]
    seed               = cfg["project"]["random_seed"]

    # Group training images by class
    class_groups: Dict[str, List[Tuple[ImageRecord, Path]]] = defaultdict(list)
    for rec, dst in train_records_with_paths:
        class_groups[rec.disease_label].append((rec, dst))

    # Decide augmentation per class
    aug_tasks: List[Tuple[Path, Path, bool]] = []  # (src_dst_path, aug_dst_path, is_minority)
    aug_meta: List[Tuple[str, str, str, bool]] = []  # (path, label, part, is_aug)

    for label, group in class_groups.items():
        n_original = len(group)
        is_minority = n_original < minority_threshold

        if not is_minority:
            # No augmentation needed; optionally add base aug copies (skipped here)
            logger.debug(f"'{label}' ({n_original} images): majority class, no augmentation.")
            continue

        n_needed = max(0, target_min_count - n_original)
        logger.info(
            f"'{label}' ({n_original} images): minority class. "
            f"Generating {n_needed} augmented copies to reach {target_min_count}."
        )

        rng = random.Random(seed + hash(label) % 10000)
        generated = 0
        copy_counter = 0

        # Cycle through source images, generating augmented copies
        source_pool = [dst for (_, dst) in group]
        while generated < n_needed:
            src_path = rng.choice(source_pool)
            aug_filename = f"aug_{copy_counter:06d}__{src_path.stem}.jpg"
            dst_path = src_path.parent / aug_filename
            aug_tasks.append((src_path, dst_path, True))  # is_minority=True
            aug_meta.append((str(dst_path), label, group[0][0].plant_part, True))
            generated += 1
            copy_counter += 1

    if not aug_tasks:
        logger.info("No augmentation needed (all classes above minority_threshold).")
        return []

    logger.info(f"Generating {len(aug_tasks):,} augmented images with {num_workers} workers…")

    errors = 0
    with ProcessPoolExecutor(
        max_workers=num_workers,
        initializer=_init_aug_worker,
        initargs=(aug_cfg, seed),
    ) as executor:
        futures = {
            executor.submit(_generate_augmented_image, task): task
            for task in aug_tasks
        }
        for future in tqdm(
            as_completed(futures),
            total=len(aug_tasks),
            desc="  Augmentation",
            disable=not show_progress,
        ):
            dst_path, error = future.result()
            if error:
                errors += 1
                logger.debug(f"Augmentation error: {error}")

    logger.info(
        f"Augmentation complete. "
        f"{len(aug_tasks) - errors:,} images written, {errors} failed."
    )
    return aug_meta
