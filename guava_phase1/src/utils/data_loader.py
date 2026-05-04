"""
src/utils/data_loader.py
────────────────────────
PyTorch Dataset and DataLoader for Phase 2 training.

Design:
  - Reads from labels.csv (produced by Phase 1).
  - Applies ImageNet normalisation (mean/std) at load time.
  - Training split gets light online augmentation (in addition to the
    offline augmentation done in Phase 1) — specifically random horizontal
    flip and colour jitter. This is intentionally mild to avoid
    over-augmenting already-augmented images.
  - Val/test splits get only normalisation (no augmentation ever).
  - Handles label remapping (Yld → Yellow Leaf Disease, etc.).
  - Returns (image_tensor, label_id, image_path) for traceability.
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms

logger = logging.getLogger(__name__)

# ImageNet normalisation — standard for transfer learning
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD  = [0.229, 0.224, 0.225]


class GuavaDataset(Dataset):
    """
    PyTorch Dataset for guava disease classification.

    Parameters
    ----------
    labels_csv : Path
        Path to labels.csv from Phase 1.
    split : str
        'train', 'val', or 'test'.
    data_root : Path
        Root directory that labels.csv image_path values are relative to.
    label_remap : dict
        Optional remapping of raw folder labels to display names.
    transform : callable
        torchvision transform to apply.
    """

    def __init__(
        self,
        labels_csv: Path,
        split: str,
        data_root: Path,
        label_remap: Optional[Dict[str, str]] = None,
        transform=None,
    ):
        df = pd.read_csv(labels_csv)
        df = df[df["split"] == split].reset_index(drop=True)

        if df.empty:
            raise ValueError(f"No rows found for split='{split}' in {labels_csv}")

        self.data_root  = Path(data_root)
        self.transform  = transform
        self.label_remap = label_remap or {}

        # Apply label remapping
        df["display_label"] = df["disease_label"].map(
            lambda x: self.label_remap.get(x, x)
        )

        # Build stable label → id mapping (alphabetical on display labels)
        all_labels = sorted(df["display_label"].unique())
        self.label_to_id: Dict[str, int] = {l: i for i, l in enumerate(all_labels)}
        self.id_to_label: Dict[int, str] = {i: l for l, i in self.label_to_id.items()}
        self.num_classes = len(all_labels)

        self.image_paths: List[str] = df["image_path"].tolist()
        self.labels: List[str]      = df["display_label"].tolist()
        self.label_ids: List[int]   = [self.label_to_id[l] for l in self.labels]

        logger.info(
            f"GuavaDataset [{split}]: {len(self):,} images, "
            f"{self.num_classes} classes."
        )

    def __len__(self) -> int:
        return len(self.image_paths)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, int, str]:
        rel_path = self.image_paths[idx]
        abs_path = self.data_root / rel_path

        try:
            img = Image.open(abs_path).convert("RGB")
        except Exception as exc:
            logger.warning(f"Failed to load image {abs_path}: {exc}. Using blank.")
            img = Image.new("RGB", (224, 224), color=(128, 128, 128))

        if self.transform:
            img = self.transform(img)

        return img, self.label_ids[idx], str(rel_path)


def get_transforms(split: str) -> transforms.Compose:
    """
    Return appropriate transforms for train/val/test.

    Train: mild online augmentation + normalisation.
    Val/Test: resize + centre crop + normalisation only.
    """
    if split == "train":
        return transforms.Compose([
            transforms.Resize((256, 256)),
            transforms.RandomCrop(224),
            transforms.RandomHorizontalFlip(p=0.5),
            transforms.ColorJitter(
                brightness=0.15, contrast=0.15,
                saturation=0.15, hue=0.05
            ),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ])
    else:
        return transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ])


def build_dataloaders(
    labels_csv: Path,
    data_root: Path,
    label_remap: Dict[str, str],
    batch_size: int,
    num_workers: int,
    pin_memory: bool = True,
) -> Tuple[DataLoader, DataLoader, DataLoader, GuavaDataset]:
    """
    Build train, val, and test DataLoaders.

    Returns
    -------
    (train_loader, val_loader, test_loader, train_dataset)
    train_dataset is returned so label_to_id mapping is accessible.
    """
    train_ds = GuavaDataset(
        labels_csv=labels_csv, split="train",
        data_root=data_root, label_remap=label_remap,
        transform=get_transforms("train"),
    )
    val_ds = GuavaDataset(
        labels_csv=labels_csv, split="val",
        data_root=data_root, label_remap=label_remap,
        transform=get_transforms("val"),
    )
    # Sync label mapping from train to val/test to ensure consistency
    val_ds.label_to_id = train_ds.label_to_id
    val_ds.id_to_label = train_ds.id_to_label
    val_ds.label_ids   = [train_ds.label_to_id[l] for l in val_ds.labels]

    test_ds = GuavaDataset(
        labels_csv=labels_csv, split="test",
        data_root=data_root, label_remap=label_remap,
        transform=get_transforms("test"),
    )
    test_ds.label_to_id = train_ds.label_to_id
    test_ds.id_to_label = train_ds.id_to_label
    test_ds.label_ids   = [train_ds.label_to_id[l] for l in test_ds.labels]

    train_loader = DataLoader(
        train_ds, batch_size=batch_size, shuffle=True,
        num_workers=num_workers, pin_memory=pin_memory,
        drop_last=True, persistent_workers=(num_workers > 0),
    )
    val_loader = DataLoader(
        val_ds, batch_size=batch_size, shuffle=False,
        num_workers=num_workers, pin_memory=pin_memory,
        persistent_workers=(num_workers > 0),
    )
    test_loader = DataLoader(
        test_ds, batch_size=batch_size, shuffle=False,
        num_workers=num_workers, pin_memory=pin_memory,
        persistent_workers=(num_workers > 0),
    )

    logger.info(
        f"DataLoaders ready — "
        f"train: {len(train_ds):,} | val: {len(val_ds):,} | test: {len(test_ds):,}"
    )
    return train_loader, val_loader, test_loader, train_ds