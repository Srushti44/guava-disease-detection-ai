# Guava Disease Management – Phase 1: Data Preparation

## Overview

Phase 1 prepares the raw image dataset for model training. It:

1. Scans the raw folder structure and indexes all images
2. Removes exact duplicates (MD5) and near-duplicates (pHash)
3. Splits the data into **train / val / test** (70/15/15, stratified by disease class)
4. Applies **resize + CLAHE** preprocessing to all images (224×224)
5. Generates **augmented copies** of minority-class training images to balance the dataset
6. Writes `labels.csv`, `class_info.csv`, and `class_weights.json`

All processing runs on **CPU only** on Windows. No GPU required for Phase 1.

---

## Project Structure

```
guava_phase1/
├── config/
│   └── config.yaml          ← all parameters (edit this before running)
├── src/
│   ├── config_loader.py     ← YAML loading + validation
│   ├── logger_setup.py      ← logging configuration
│   ├── dataset_scanner.py   ← raw dataset indexing
│   ├── deduplicator.py      ← MD5 + pHash deduplication
│   ├── splitter.py          ← stratified train/val/test split
│   ├── preprocessor.py      ← resize + CLAHE + write to disk
│   ├── augmentor.py         ← minority-class augmentation
│   └── metadata_writer.py   ← CSV + JSON output
├── tests/
│   └── test_phase1.py       ← unit tests
├── logs/                    ← created at runtime
├── output/                  ← created at runtime
├── run_phase1.py            ← main entry point
├── requirements.txt
├── DESIGN.md                ← design decisions and rationale
└── README.md                ← this file
```

---

## Setup Instructions

### 1. Create and activate a virtual environment (recommended)

Open **Command Prompt** or **PowerShell** in the project folder:

```cmd
python -m venv venv
venv\Scripts\activate
```

### 2. Install dependencies

```cmd
pip install -r requirements.txt
```

> **Note**: `opencv-python` includes all necessary C++ binaries for Windows.
> No additional system libraries are required.

### 3. Configure the dataset path

Open `config/config.yaml` and verify the `data_root` path matches your dataset:

```yaml
paths:
  data_root: "D:/guava disease management project/dataset"
  output_dir: "./output"
```

Your dataset must have this structure:
```
D:/guava disease management project/dataset/
├── fruit/
│   ├── fruit_anthracnose/
│   ├── fruit_black_mold/
│   ├── fruit_healthy/
│   ├── fruit_scab/
│   └── fruit_stylerendroot/
└── leaf/
    ├── Algal Spot/
    ├── Anthracnose/
    ├── Canker/
    ... (all disease folders)
```

---

## Running Phase 1

### Basic run (uses config.yaml defaults)

```cmd
python run_phase1.py
```

### With explicit paths

```cmd
python run_phase1.py \
  --data_root "D:/guava disease management project/dataset" \
  --output_dir ./output \
  --config config/config.yaml
```

### Faster run (skip near-duplicate pHash detection)

pHash detection can be slow on CPU for large datasets. If you want to skip it
for a quick first run:

```cmd
python run_phase1.py --skip_near_dedup
```

### Verbose debug logging

```cmd
python run_phase1.py --log_level DEBUG
```

### Control parallelism

```cmd
python run_phase1.py --num_workers 4
```

> **Tip**: On Windows, the default is `cpu_count() - 1`. If you have 8 logical
> cores, 7 workers will be used. Set to `1` if you encounter memory issues.

---

## Expected Outputs

After a successful run, the `output/` directory will contain:

```
output/
├── processed_224/
│   ├── train/
│   │   ├── Anthracnose/
│   │   │   ├── leaf__img001.jpg          ← real image
│   │   │   ├── leaf__img002.jpg
│   │   │   ├── aug_000001__img001.jpg    ← augmented copy (minority only)
│   │   │   └── ...
│   │   ├── Healthy/
│   │   ├── Algal_Spot/
│   │   └── ...
│   ├── val/
│   │   ├── Anthracnose/
│   │   └── ...
│   └── test/
│       ├── Anthracnose/
│       └── ...
├── labels.csv
├── class_info.csv
└── class_weights.json

logs/
├── preprocessing.log         ← full pipeline log
├── duplicates_exact.log      ← MD5 duplicates removed
├── duplicates_near.log       ← pHash near-duplicates removed
└── corrupt_images.log        ← unreadable/corrupt images skipped
```

### labels.csv columns

| Column | Description |
|---|---|
| `image_path` | Relative path from `output/` |
| `disease_label` | Disease class name (e.g., "Anthracnose") |
| `disease_id` | Integer ID (0-based, alphabetical) |
| `plant_part` | "leaf" or "fruit" |
| `split` | "train", "val", or "test" |
| `augmented` | True if synthetically generated, False if real |

### class_info.csv columns

| Column | Description |
|---|---|
| `disease_label` | Class name |
| `original_count` | Raw image count before deduplication |
| `train_count_real` | Real training images (after dedup + split) |
| `train_count_augmented` | Synthetic augmented copies generated |
| `train_count_total` | Total training images (real + augmented) |
| `val_count` | Validation images (always real) |
| `test_count` | Test images (always real) |
| `augmentation_multiplier` | aug / real ratio |

### class_weights.json

```json
{
  "Algal Spot": 2.341,
  "Anthracnose": 0.782,
  "Healthy": 0.641,
  ...
}
```

Use these weights in Phase 2 model training:
- **PyTorch**: `torch.nn.CrossEntropyLoss(weight=torch.tensor([...]))`
- **Keras**: `model.fit(..., class_weight={0: w0, 1: w1, ...})`
- **YOLOv8**: passed as custom loss parameter (Phase 2 will handle this)

---

## Running Unit Tests

```cmd
python -m pytest tests/ -v
```

For coverage report:

```cmd
python -m pytest tests/ -v --cov=src --cov-report=term-missing
```

---

## Estimated Runtime (CPU, 60k images)

| Stage | Estimated time |
|---|---|
| Scan + index | 1–2 min |
| MD5 exact dedup | 3–5 min |
| pHash near dedup | 15–30 min |
| Preprocessing (resize + CLAHE) | 20–40 min |
| Augmentation | 10–20 min |
| Metadata writing | < 1 min |
| **Total** | **~50–100 min** |

> Times are for 60k images on a 6-core CPU. The `--skip_near_dedup` flag reduces
> total time to approximately 35–65 minutes.

---

## Troubleshooting

**`FileNotFoundError: data_root not found`**  
→ Check your `data_root` path in `config.yaml`. Use forward slashes or escape backslashes:
`"D:/guava disease management project/dataset"` or `"D:\\guava disease management project\\dataset"`

**`ModuleNotFoundError: No module named 'cv2'`**  
→ Run `pip install opencv-python`

**`ModuleNotFoundError: No module named 'albumentations'`**  
→ Run `pip install albumentations`

**Memory error during pHash clustering**  
→ Reduce `num_workers` to 2 or 1, or use `--skip_near_dedup`

**Pipeline stops with `No images found`**  
→ Verify that `dataset.source_dirs` in config.yaml matches your actual folder names
(`fruit` and `leaf`), and that images inside are `.jpg` or `.png` files.

---

## Next Steps (Phase 2)

After Phase 1 completes:
1. Upload `output/processed_224/` to Google Drive or Colab.
2. Use `labels.csv` and `class_weights.json` in Phase 2 training scripts.
3. Phase 2 will train YOLOv8-cls and MobileNetV2/VGG16 on the processed data.
