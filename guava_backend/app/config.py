import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
DB_PATH = BASE_DIR / "guava_history.db"

# Model Config Paths
LABEL_MAPPING_PATH = MODELS_DIR / "label_mapping.json"
CONFIDENCE_CONFIG_PATH = MODELS_DIR / "confidence_config.json"
ENSEMBLE_CONFIG_PATH = MODELS_DIR / "ensemble_config.json"

# Data Files
DISEASE_LIBRARY_PATH = DATA_DIR / "disease_library.csv"
REGION_VARIETY_PATH = DATA_DIR / "region_variety.csv"

# Global Thresholds (Fallbacks if config.json missing)
INVALID_THRESHOLD = 0.30
RETAKE_THRESHOLD = 0.50
WARNING_THRESHOLD = 0.70

# Image Settings
IMG_SIZE = (224, 224)
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

# Supported Languages
SUPPORTED_LANGUAGES = ["en", "hi"]

# Create necessary directories
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)
