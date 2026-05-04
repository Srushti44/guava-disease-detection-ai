# GuavaMD Backend - Phase 3 (Windows)

This is the production-grade FastAPI backend for the **AI-powered Guava Disease Detection System**. It uses an ONNX ensemble model (MobileNetV2 + EfficientNetV2-S) for high-speed local inference.

## 🚀 Quick Start (Windows)

### 1. Prerequisites
- Python 3.10 or 3.11 installed.
- Virtual Environment (`venv`).

### 2. Setup
Open your terminal (PowerShell or Command Prompt) in the `guava_backend` folder:

```powershell
# Create virtual environment
python -m venv venv

# Activate it
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Model Verification
Ensure the following files are present in the `models/` folder:
- `mobilenet_v2.onnx`
- `efficientnet_v2_s.onnx`
- `label_mapping.json`
- `ensemble_config.json`
- `confidence_config.json`

### 4. Running the Server
Start the backend using the provided entry point:

```powershell
python run.py
```
The server will start at `http://127.0.0.1:8000`.

### 5. Testing the API
In a **separate** terminal (with the venv activated):
```powershell
python test_api.py
```

## 🛠 Features
- **Ensemble Inference**: Combines two state-of-the-art models for maximum accuracy.
- **Context Engine**: Real-time seasonal bahar detection and regional variety lookup.
- **Farmer Support**: Localized remedies in English and Hindi.
- **History Tracking**: SQLite database for managing past diagnoses and feedback.
- **Production Ready**: Robust error handling, path validation, and structured logging.

## 📂 Folder Structure
- `app/`: Core logic and FastAPI routes.
- `data/`: CSV lookup libraries.
- `models/`: ONNX weights and deployment configs.
- `uploads/`: Temporary storage for uploaded diagnosis images.
- `guava_history.db`: SQLite database file (generated on first run).
