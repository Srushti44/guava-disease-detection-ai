# Guava Disease Management – Phase 2: Model Training

## What This Phase Produces
- Trained **YOLOv8s-cls** model (`yolo_best.pt`)
- Trained **MobileNetV2** model (`mobilenet_best.pth`)
- **Ensemble evaluation** on test set (accuracy, macro F1, confusion matrices)
- **Training curves** and per-class metrics
- `phase2_summary.json` — input for Phase 3 backend

---

## Folder Structure

```
guava_phase2/
├── config/
│   └── phase2_config.yaml       ← all hyperparameters
├── src/
│   ├── losses/
│   │   └── focal_loss.py        ← Focal Loss with class weights
│   ├── training/
│   │   ├── train_mobilenet.py   ← MobileNetV2 training pipeline
│   │   ├── train_yolo.py        ← YOLOv8 training pipeline
│   │   └── ensemble.py          ← ensemble + inference
│   ├── evaluation/
│   │   └── metrics.py           ← F1, confusion matrix, calibration
│   ├── utils/
│   │   ├── config_loader.py     ← YAML loading, seeds, device
│   │   └── data_loader.py       ← PyTorch DataLoaders
│   └── logger_setup.py
├── run_phase2.py                ← local entry point (if not using Colab)
├── guava_phase2_colab.ipynb     ← Google Colab notebook ← USE THIS
└── requirements_phase2.txt
```

---

## How to Run (Google Colab — Recommended)

### Step 1: Upload Phase 1 output to Google Drive

Your Phase 1 output folder is at:
```
D:/machine learning project/guava_phase1/output/
```

Upload the **entire `output/` folder** to Google Drive at:
```
My Drive/guava_project/output/
```

The folder must contain:
```
output/
  processed_224/
    train/   ← disease subfolders with images
    val/
    test/
  class_weights.json
  labels.csv
  class_info.csv
```

**How to upload:**
- Go to drive.google.com
- Create folder: `guava_project`
- Drag and drop your `output/` folder into it
- Wait for upload to complete (~8-12 GB, may take 30-60 min depending on internet speed)

### Step 2: Upload this code folder to Google Drive

Upload the entire `guava_phase2/` folder to:
```
My Drive/guava_project/guava_phase2/
```

### Step 3: Open the notebook in Colab

1. Go to `colab.research.google.com`
2. File → Open notebook → Google Drive
3. Navigate to `guava_project/guava_phase2/guava_phase2_colab.ipynb`
4. **Runtime → Change runtime type → T4 GPU → Save**
5. Run cells top to bottom

### Step 4: After training completes

Download from Google Drive (`output/model_weights/`):
- `mobilenet_best.pth`
- `yolo_best.pt`
- `output/results/phase2_summary.json`

These are the inputs for Phase 3 (FastAPI backend).

---

## Expected Training Times (T4 GPU)

| Model | Epochs | Est. Time |
|---|---|---|
| MobileNetV2 | 30 | 30–50 min |
| YOLOv8s-cls | 50 | 20–40 min |
| **Total** | — | **~1–1.5 hours** |

---

## Expected Results (Target)

| Metric | Target |
|---|---|
| Ensemble Accuracy | > 90% |
| Macro F1 | > 0.85 |
| Weighted F1 | > 0.88 |

If results are below target, check:
1. `class_info.csv` — are minority classes well represented after augmentation?
2. YOLO training plots — did loss converge?
3. MobileNet training curves — any overfitting (train acc >> val acc)?

---

## Checkpoint Resume

**MobileNetV2:** If Colab disconnects, simply re-run Cell 8. It automatically
detects `mobilenet_latest.pth` and resumes training from the last saved epoch.

**YOLOv8:** If Colab disconnects, re-run Cell 10. YOLO detects `last.pt` and
sets `resume=True` automatically.

---

## Output Files

After training, `output/` will contain:

```
output/
  model_weights/
    mobilenet_best.pth          ← best MobileNetV2 (by val accuracy)
    mobilenet_latest.pth        ← latest checkpoint (for resume)
    yolo_best.pt                ← best YOLOv8 weights
    yolo_runs/guava_cls/        ← YOLO training artifacts
  results/
    phase2_summary.json         ← key metrics + model paths
    mobilenet_training_history.csv
    mobilenet_training_curves.png
    ensemble_confusion_matrix.png
    yolo_confusion_matrix.png
    mobilenet_confusion_matrix.png
  logs/
    phase2_training.log
```

---

## Confidence Thresholds (for Phase 3)

Defined in `config/phase2_config.yaml`:

| Condition | Action |
|---|---|
| Max confidence < 0.40 | "Invalid image — please upload a guava leaf or fruit photo" |
| Max confidence 0.40–0.55 | "Low confidence — please retake in better lighting" + show top 2 predictions |
| Max confidence > 0.55 | Show predicted disease + treatment recommendation |