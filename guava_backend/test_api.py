"""
test_api.py
Tests all GuavaMD API endpoints including the new /chat and /voice endpoints.
Run: python test_api.py
Make sure the server is running: python run.py
"""

import requests
import json
import os

BASE_URL = "http://localhost:8000"

# ── Test image path ──────────────────────────────────────────────────────────
# Update this path to any guava leaf image on your machine
TEST_IMAGE = "D:/machine learning project/dataset/leaf/Healthy/10025.jpg"


def print_result(endpoint: str, response: dict):
    print(f"\n{'='*55}")
    print(f"  Testing {endpoint}")
    print(f"{'='*55}")
    print(json.dumps(response, indent=2, ensure_ascii=False))


def test_health():
    r = requests.get(f"{BASE_URL}/health")
    print_result("/health", r.json())


def test_languages():
    r = requests.get(f"{BASE_URL}/languages")
    print_result("/languages", r.json())


def test_predict_english():
    if not os.path.exists(TEST_IMAGE):
        print(f"\n[SKIP] /predict (English) — image not found: {TEST_IMAGE}")
        return None

    with open(TEST_IMAGE, "rb") as f:
        r = requests.post(
            f"{BASE_URL}/predict",
            files={"file": ("test.jpg", f, "image/jpeg")},
            data={
                "farmer_id": "FARMER_001",
                "district": "Lucknow",
                "language": "en",
                "generate_voice": "false"
            }
        )
    result = r.json()
    print_result("/predict (English)", result)
    return result


def test_predict_hindi():
    if not os.path.exists(TEST_IMAGE):
        print(f"\n[SKIP] /predict (Hindi) — image not found: {TEST_IMAGE}")
        return None

    with open(TEST_IMAGE, "rb") as f:
        r = requests.post(
            f"{BASE_URL}/predict",
            files={"file": ("test.jpg", f, "image/jpeg")},
            data={
                "farmer_id": "FARMER_002",
                "district": "Prayagraj",
                "language": "hi",
                "generate_voice": "false"
            }
        )
    result = r.json()
    print_result("/predict (Hindi)", result)
    return result


def test_predict_marathi():
    if not os.path.exists(TEST_IMAGE):
        print(f"\n[SKIP] /predict (Marathi) — image not found: {TEST_IMAGE}")
        return None

    with open(TEST_IMAGE, "rb") as f:
        r = requests.post(
            f"{BASE_URL}/predict",
            files={"file": ("test.jpg", f, "image/jpeg")},
            data={
                "farmer_id": "FARMER_003",
                "district": "Maharashtra",
                "language": "mr",
                "generate_voice": "false"
            }
        )
    result = r.json()
    print_result("/predict (Marathi)", result)
    return result


def test_chat_english(disease: str = "Anthracnose", confidence: float = 0.92):
    r = requests.post(
        f"{BASE_URL}/chat",
        json={
            "question": "How much copper fungicide should I mix with water?",
            "disease": disease,
            "confidence": confidence,
            "variety": "Allahabad Safeda",
            "season": "Mrig Bahar",
            "language": "en",
            "generate_voice": False
        }
    )
    print_result("/chat (English)", r.json())


def test_chat_hindi(disease: str = "Anthracnose", confidence: float = 0.92):
    r = requests.post(
        f"{BASE_URL}/chat",
        json={
            "question": "कॉपर फंगीसाइड कितना पानी में मिलाऊँ?",
            "disease": disease,
            "confidence": confidence,
            "variety": "Allahabad Safeda",
            "season": "Mrig Bahar",
            "language": "hi",
            "generate_voice": False
        }
    )
    print_result("/chat (Hindi)", r.json())


def test_chat_tamil(disease: str = "Canker", confidence: float = 0.85):
    r = requests.post(
        f"{BASE_URL}/chat",
        json={
            "question": "இந்த நோயை எப்படி தடுக்கலாம்?",
            "disease": disease,
            "confidence": confidence,
            "variety": "Red Guava",
            "season": "Mrig Bahar",
            "language": "ta",
            "generate_voice": False
        }
    )
    print_result("/chat (Tamil)", r.json())


def test_voice():
    r = requests.post(
        f"{BASE_URL}/voice",
        data={
            "text": "आपके पौधे में एंथ्रेक्नोज रोग पाया गया है। कृपया तुरंत उपचार करें।",
            "language": "hi"
        }
    )
    print_result("/voice (Hindi TTS)", r.json())


def test_feedback():
    r = requests.post(
        f"{BASE_URL}/feedback",
        json={
            "diagnosis_id": 1,
            "farmer_id": "FARMER_001",
            "corrected_label": "Anthracnose",
            "comments": "The leaf had dark spots not just yellowing"
        }
    )
    print_result("/feedback", r.json())


def test_history():
    r = requests.get(f"{BASE_URL}/history/FARMER_001?limit=5")
    print_result("/history/FARMER_001", r.json())


# ── Run all tests ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n🌿 GuavaMD API Test Suite v2.0")
    print("Make sure python run.py is running in another terminal.\n")

    test_health()
    test_languages()

    # Predict tests
    result = test_predict_english()
    test_predict_hindi()
    test_predict_marathi()

    # Chat tests — use disease from predict result if available
    disease = result.get("disease_en", "Anthracnose") if result else "Anthracnose"
    confidence = result.get("confidence", 0.92) if result else 0.92

    test_chat_english(disease, confidence)
    test_chat_hindi(disease, confidence)
    test_chat_tamil()

    # Voice test
    test_voice()

    # Utility tests
    test_feedback()
    test_history()

    print("\n✅ All tests complete!")