# DESIGN.md – Phase 1 Design Decisions

## 1. Target minimum count per class: 3,000

**Why 3,000?**
Transfer learning with ImageNet-pretrained CNNs (VGG16, MobileNetV2) and YOLOv8-cls
requires relatively fewer images than training from scratch. Empirical results in the
plant disease domain (PlantVillage, RiceLeafy, etc.) consistently show:

- Below 1,000 real images per class: even with augmentation, validation metrics are
  unstable and confidence scores are poorly calibrated.
- 2,000–5,000 images per class: sweet spot for fine-tuning. Val metrics converge
  and generalise to farmer-captured photos.
- Above 5,000 augmented copies of a small real set: diminishing returns and risk of
  the model learning augmentation artefacts rather than disease features.

Our minority classes have 943–2,000 real images. Augmenting to 3,000 means generating
at most ~2,057 synthetic copies from ~943 originals (≈ 2.2× multiplier). This is
conservative and well within safe range. The config allows changing this target.

## 2. Augmentation selection

### Base augmentation (all classes)
| Transform | Rationale |
|---|---|
| HorizontalFlip | Leaves/fruit look symmetric; flip is always valid |
| Rotate ±15° | Farmers hold phones at various angles |
| BrightnessContrast ±20% | Outdoor lighting varies dramatically (morning fog vs noon sun) |

### Extra augmentation (minority classes only)
| Transform | Rationale |
|---|---|
| RandomResizedCrop (0.7–1.0) | Simulates partial leaf captures; forces model to generalise beyond full-leaf context |
| GaussNoise | Simulates low-end smartphone sensors common among rural farmers |
| CoarseDropout (cutout) | Forces model to use distributed lesion features, not a single bright spot |
| HueSaturationValue | Plant colour varies by variety, soil, and season; hue jitter makes model robust to colour shifts |

### Why offline (not online) augmentation?
Online augmentation is statistically superior (new random transforms each epoch) but
requires the Phase 2 dataloader to implement the same pipeline. Since Phase 2 uses
YOLOv8's built-in dataloader (which has its own augmentation) and a custom Keras/PyTorch
dataloader for the secondary model, offline augmentation simplifies both implementations.
A small amount of additional online augmentation can be added in Phase 2 without conflict.

## 3. Duplicate detection

### Exact duplicates (MD5)
MD5 is sufficient for exact file-level deduplication. SHA-256 is more collision-resistant
but the collision probability of MD5 across ~100k images is negligible (2^{-128}).
MD5 is faster to compute.

**Tie-breaking**: when two files have the same MD5, we keep the larger file (by bytes).
Rationale: a larger JPEG at the same content may have been saved at higher quality
settings, preserving more detail. If sizes are equal, we keep the lexicographically
first path (deterministic across runs).

### Near-duplicates (pHash)
Perceptual hash (pHash) of size 8 produces a 64-bit hash. The pHash algorithm:
1. Reduces the image to 32×32, converts to greyscale.
2. Applies DCT (Discrete Cosine Transform).
3. Takes the top-left 8×8 of the DCT (low-frequency components).
4. Compares each cell to the mean: above → 1, below → 0.

**Hamming threshold = 10**: With a 64-bit hash, two identical images always have
distance 0. Slightly resized copies typically have distance 2–5. Augmented copies
(flip, rotation, crop) have distance 8–15. A threshold of 10 catches resized/slightly
processed copies while avoiding false positives between different diseases that happen
to have similar global frequency profiles. This threshold is consistent with the
imagehash library's recommendations.

**BK-tree**: O(n log n) expected search vs O(n²) brute-force. For 50k+ images,
brute-force would require ~2.5 billion comparisons; BK-tree reduces this to ~50k–200k.

## 4. CLAHE parameters

- **clipLimit = 2.0**: Standard for plant disease images. Values above 3.0 introduce
  visible noise; below 1.5, the enhancement is too mild for low-contrast images.
- **tileGridSize = (8, 8)**: Divides 224×224 into 28×28 pixel tiles. This is fine
  enough to enhance local lesion contrast without creating tile boundary artefacts.

CLAHE is applied to the L channel in LAB colour space (not to RGB directly) to avoid
colour distortion while enhancing luminance contrast. This is the standard approach
in plant pathology imaging literature.

## 5. Stratified splitting

Stratification ensures every class is represented in train/val/test proportionally.
Without stratification, a random split of a severely imbalanced dataset could
accidentally put all minority-class examples into train, leaving val/test with zero
examples of rare diseases — making evaluation metrics meaningless.

We use a manual stratified split (not sklearn's `train_test_split` with stratify)
to avoid adding scikit-learn as a dependency in Phase 1 (keeping requirements minimal).
The implementation is functionally identical.

## 6. Class weights formula

```
weight[c] = total_train / (num_classes × count_train[c])
```

This is sklearn's `class_weight='balanced'` formula. It down-weights majority classes
and up-weights minority classes in the loss function. The result: the effective gradient
contribution from each class is equalised even if their sample counts differ.

Weights are computed on **post-augmentation** training counts because that is what the
model sees during training. After augmentation, minority classes are close to 3,000,
so their weights will be close to 1.0. This is correct: we do not want to double-penalise
them (once via augmentation, once via loss weighting). The weight primarily corrects for
any residual imbalance.

## 7. Output format: JPEG/95 (not NPY)

Images are saved as JPEG quality 95 (not `.npy` float32 arrays) because:
1. **Space**: A 224×224 float32 array is 224 × 224 × 3 × 4 = 602 KB; a JPEG/95 is
   ≈ 15–25 KB. With 60k+ images, NPY would require ~36 GB vs ~1.5 GB for JPEG.
2. **Compatibility**: Standard JPEG files work with any dataloader (PyTorch, Keras,
   YOLOv8's built-in loader) without custom deserialization.
3. **Negligible quality loss**: JPEG/95 is visually lossless for this use case; the
   quantisation error is far below the signal-to-noise ratio of plant disease features.

Normalisation (mean subtraction, std division) is applied at dataloader time. The
parameters are recorded in `config.yaml` for reproducibility.

## 8. Parallelism strategy

We use `concurrent.futures.ProcessPoolExecutor` (process-based, not thread-based)
because:
- OpenCV releases the GIL but PIL does not consistently; process-based avoids GIL
  contention entirely.
- Each worker gets its own copy of the augmentation pipeline (Albumentations is
  not thread-safe for augmentation state).
- On Windows, `ProcessPoolExecutor` uses `spawn` (not `fork`); worker initialisation
  via `initializer=` ensures each process gets its state without pickling large objects
  through the task queue.
