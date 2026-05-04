"""
src/splitter.py
───────────────
Performs a stratified train / val / test split on the deduplicated image index.

Guarantees:
  - No image appears in more than one split.
  - Each split preserves the class distribution (stratified).
  - Random state is seeded for reproducibility.
  - Classes with fewer than 10 images trigger a WARNING.
"""

import logging
import random
from collections import defaultdict
from typing import Dict, List, Tuple

from src.dataset_scanner import ImageRecord

logger = logging.getLogger(__name__)


def stratified_split(
    records: List[ImageRecord],
    train_ratio: float,
    val_ratio: float,
    test_ratio: float,
    random_seed: int,
) -> Tuple[List[ImageRecord], List[ImageRecord], List[ImageRecord]]:
    """
    Split records into train / val / test sets with stratification by disease label.

    Parameters
    ----------
    records : list[ImageRecord]
        Full deduplicated image index.
    train_ratio : float
        Fraction for training (e.g. 0.70).
    val_ratio : float
        Fraction for validation (e.g. 0.15).
    test_ratio : float
        Fraction for test (e.g. 0.15).
    random_seed : int
        Seed for reproducibility.

    Returns
    -------
    (train, val, test) : tuple of lists of ImageRecord
    """
    assert abs(train_ratio + val_ratio + test_ratio - 1.0) < 1e-6, \
        "Split ratios must sum to 1.0"

    rng = random.Random(random_seed)

    # Group by disease label
    class_groups: Dict[str, List[ImageRecord]] = defaultdict(list)
    for r in records:
        class_groups[r.disease_label].append(r)

    train_all: List[ImageRecord] = []
    val_all:   List[ImageRecord] = []
    test_all:  List[ImageRecord] = []

    for label, group in sorted(class_groups.items()):
        n = len(group)
        if n < 10:
            logger.warning(
                f"Class '{label}' has only {n} images after deduplication. "
                "This is extremely small – consider collecting more data."
            )
        if n < 3:
            logger.warning(
                f"Class '{label}' has fewer than 3 images – cannot create all splits. "
                "Assigning all to train."
            )
            train_all.extend(group)
            continue

        rng.shuffle(group)

        n_test  = max(1, round(n * test_ratio))
        n_val   = max(1, round(n * val_ratio))
        n_train = n - n_val - n_test

        if n_train < 1:
            # Pathological case: very few images
            n_train = 1
            n_val   = max(0, n - n_train - n_test)
            n_test  = n - n_train - n_val

        train_all.extend(group[:n_train])
        val_all.extend(group[n_train : n_train + n_val])
        test_all.extend(group[n_train + n_val :])

    logger.info(
        f"Split complete — train: {len(train_all):,} | "
        f"val: {len(val_all):,} | test: {len(test_all):,}"
    )
    _log_split_summary(train_all, val_all, test_all)
    return train_all, val_all, test_all


def _log_split_summary(
    train: List[ImageRecord],
    val: List[ImageRecord],
    test: List[ImageRecord],
) -> None:
    """Log per-class split counts at DEBUG level."""
    from collections import Counter
    t_cnt = Counter(r.disease_label for r in train)
    v_cnt = Counter(r.disease_label for r in val)
    te_cnt = Counter(r.disease_label for r in test)
    all_labels = sorted(set(t_cnt) | set(v_cnt) | set(te_cnt))

    logger.debug("── Per-class split counts ──────────────────────────────")
    logger.debug(f"  {'Label':<30s} {'Train':>7} {'Val':>7} {'Test':>7}")
    for lbl in all_labels:
        logger.debug(
            f"  {lbl:<30s} {t_cnt.get(lbl, 0):>7,} "
            f"{v_cnt.get(lbl, 0):>7,} {te_cnt.get(lbl, 0):>7,}"
        )
