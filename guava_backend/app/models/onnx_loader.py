import json
import numpy as np
import onnxruntime as ort
from pathlib import Path
from typing import Dict, Tuple
from app.config import (
    MODELS_DIR, LABEL_MAPPING_PATH, ENSEMBLE_CONFIG_PATH, CONFIDENCE_CONFIG_PATH
)

def softmax(x):
    """Compute softmax values for each sets of scores in x."""
    e_x = np.exp(x - np.max(x, axis=1, keepdims=True))
    return e_x / e_x.sum(axis=1, keepdims=True)

class GuavaEnsembleModel:
    def __init__(self):
        self.sessions = {}
        self.label_mapping = {}
        self.weights = {"model_1": 0.5, "model_2": 0.5}
        self.thresholds = {"invalid": 0.30, "retake": 0.50, "warning": 0.70}
        self._load_resources()

    def _load_resources(self):
        # Load label mapping
        if LABEL_MAPPING_PATH.exists():
            with open(LABEL_MAPPING_PATH, 'r') as f:
                raw_mapping = json.load(f)
                # Ensure keys are integers
                self.label_mapping = {int(k): v for k, v in raw_mapping.items()}
        
        # Load ensemble weights
        if ENSEMBLE_CONFIG_PATH.exists():
            with open(ENSEMBLE_CONFIG_PATH, 'r') as f:
                config = json.load(f)
                self.weights["model_1"] = config.get("weight_1", 0.5)
                self.weights["model_2"] = config.get("weight_2", 0.5)
                self.model_1_name = config.get("model_1", "mobilenet_v2.onnx")
                self.model_2_name = config.get("model_2", "efficientnet_v2_s.onnx")
        else:
            self.model_1_name = "mobilenet_v2.onnx"
            self.model_2_name = "efficientnet_v2_s.onnx"

        # Load sessions
        paths = {
            "model_1": MODELS_DIR / self.model_1_name,
            "model_2": MODELS_DIR / self.model_2_name
        }
        
        for key, p in paths.items():
            if p.exists():
                self.sessions[key] = ort.InferenceSession(str(p), providers=['CPUExecutionProvider'])
            else:
                print(f"Warning: Model file {p} not found.")

    def predict(self, input_tensor: np.ndarray) -> Tuple[str, float, str]:
        """
        Runs ensemble inference.
        Returns: (label, confidence, status)
        """
        if not self.sessions:
            return "Error: Models not loaded", 0.0, "INVALID"

        # Get logits from both models
        probs_list = []
        for key in ["model_1", "model_2"]:
            if key in self.sessions:
                sess = self.sessions[key]
                logits = sess.run(None, {sess.get_inputs()[0].name: input_tensor})[0]
                probs_list.append(softmax(logits))
        
        # Weighted Ensemble
        if len(probs_list) == 2:
            ensemble_probs = (self.weights["model_1"] * probs_list[0] + 
                             self.weights["model_2"] * probs_list[1]) / (self.weights["model_1"] + self.weights["model_2"])
        else:
            ensemble_probs = probs_list[0]

        # Get top prediction
        class_idx = np.argmax(ensemble_probs)
        confidence = float(np.max(ensemble_probs))
        label = self.label_mapping.get(class_idx, "Unknown")

        # Determine status
        if confidence < self.thresholds["invalid"]:
            status = "INVALID"
        elif confidence < self.thresholds["retake"]:
            status = "RETAKE"
        elif confidence < self.thresholds["warning"]:
            status = "WARNING"
        else:
            status = "CONFIDENT"

        return label, confidence, status

# Singleton instance
model_service = GuavaEnsembleModel()
