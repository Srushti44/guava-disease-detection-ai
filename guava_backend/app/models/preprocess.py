import numpy as np
from PIL import Image
from app.config import IMG_SIZE, IMAGENET_MEAN, IMAGENET_STD

def preprocess_image(image: Image.Image) -> np.ndarray:
    """
    Converts a PIL image to a normalized numpy array ready for ONNX inference.
    1. Resize to 224x224
    2. Convert to RGB
    3. Normalize to [0, 1]
    4. Apply ImageNet mean and std
    5. Add batch dimension and transpose to [Batch, Channel, Height, Width]
    """
    # 1. Resize and ensure RGB
    img = image.convert("RGB").resize(IMG_SIZE, Image.Resampling.BILINEAR)
    
    # 2. Convert to numpy and normalize to [0, 1]
    img_np = np.array(img).astype(np.float32) / 255.0
    
    # 3. Apply ImageNet stats
    mean = np.array(IMAGENET_MEAN, dtype=np.float32)
    std = np.array(IMAGENET_STD, dtype=np.float32)
    img_np = (img_np - mean) / std
    
    # 4. Transpose to [C, H, W]
    img_np = img_np.transpose(2, 0, 1)
    
    # 5. Add Batch dimension [1, C, H, W]
    img_np = np.expand_dims(img_np, axis=0)
    
    return img_np
