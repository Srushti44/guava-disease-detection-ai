"""
app/main.py  —  GuavaMD Backend v3.0
All endpoints with full farmer context, severity detection, Google Auth.
"""

import os, shutil, uuid, logging
from datetime import datetime
from PIL import Image
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

from app.config import BASE_DIR, DB_PATH
from app.models.preprocess import preprocess_image
from app.models.onnx_loader import model_service
from app.context.variety_lookup import variety_service
from app.context.season import get_current_season
from app.recommendations.generator import generate_recommendation
from app.translation.translator import translation_service
from app.agent.groq_client import ask_groq
from app.utils.voice import text_to_speech
from app.severity.hsv_detector import analyse_severity
from app.database.db import init_db
from app.database.crud import (
    save_diagnosis, save_feedback,
    get_farmer_history, save_farmer, get_farmer
)
from app.utils.validators import validate_image

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.FileHandler("app.log"),
        logging.StreamHandler()
    ]
)

app = FastAPI(
    title="GuavaMD Backend",
    version="3.0.0",
    description="Guava Disease Detection API — Full Context, Severity, Multilingual Agent"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

uploads_dir = os.path.join(BASE_DIR, "uploads")
os.makedirs(uploads_dir, exist_ok=True)
app.mount("/files", StaticFiles(directory=uploads_dir), name="files")


# ── Startup ──────────────────────────────────────────────────────────────────

@app.on_event("startup")
async def startup_event():
    init_db()
    os.makedirs(os.path.join(BASE_DIR, "uploads"), exist_ok=True)
    os.makedirs(os.path.join(BASE_DIR, "uploads", "voice"), exist_ok=True)
    logger.info("GuavaMD v3.0 started.")


# ── Pydantic models ───────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    question:       str
    disease:        str
    confidence:     float
    variety:        Optional[str]   = "Unknown"
    season:         Optional[str]   = "Unknown"
    language:       Optional[str]   = "en"
    farmer_id:      Optional[str]   = "anonymous"
    generate_voice: Optional[bool]  = False
    duration_days:  Optional[int]   = 0
    affected_part:  Optional[str]   = "Unknown"
    district:       Optional[str]   = "Unknown"
    severity_pct:   Optional[float] = 0.0
    severity_level: Optional[str]   = "unknown"


class FeedbackRequest(BaseModel):
    diagnosis_id:    int
    farmer_id:       str
    corrected_label: str
    comments:        Optional[str] = ""


class RegisterRequest(BaseModel):
    farmer_id:   str
    name:        str
    district:    Optional[str] = ""
    phone:       Optional[str] = ""
    language:    Optional[str] = "en"
    experience:  Optional[str] = ""
    farm_size:   Optional[str] = ""
    auth_provider: Optional[str] = "manual"   # "manual" | "google"
    google_uid:  Optional[str] = ""


class GoogleAuthRequest(BaseModel):
    id_token: str   # Firebase ID token from frontend
    name:     Optional[str] = ""


# ── Auth & Registration ───────────────────────────────────────────────────────

@app.post("/register")
def register_farmer(data: RegisterRequest):
    """
    Register a new farmer (manual login).
    Stores details in SQLite. Returns farmer_id.
    """
    try:
        save_farmer(data.dict())
        return {"status": "success", "farmer_id": data.farmer_id}
    except Exception as e:
        logger.error(f"Register error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/auth/google")
def google_auth(data: GoogleAuthRequest):
    """
    Verify Firebase Google ID token and create/return farmer.
    Requires: pip install firebase-admin
    Falls back gracefully if firebase-admin not installed.
    """
    try:
        import firebase_admin
        from firebase_admin import credentials, auth as fb_auth

        # Initialize Firebase app once
        if not firebase_admin._apps:
            cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "firebase_credentials.json")
            if os.path.exists(cred_path):
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred)
            else:
                raise HTTPException(
                    status_code=503,
                    detail="Firebase credentials file not found. Set FIREBASE_CREDENTIALS_PATH in .env"
                )

        decoded = fb_auth.verify_id_token(data.id_token)
        google_uid = decoded["uid"]
        email      = decoded.get("email", "")
        name       = data.name or decoded.get("name", email.split("@")[0])

        # Use google_uid as farmer_id (or look up existing)
        farmer_id = f"GOOGLE_{google_uid[:8].upper()}"
        existing  = get_farmer(farmer_id)

        if not existing:
            save_farmer({
                "farmer_id":     farmer_id,
                "name":          name,
                "district":      "",
                "phone":         "",
                "language":      "en",
                "experience":    "",
                "farm_size":     "",
                "auth_provider": "google",
                "google_uid":    google_uid,
            })
            is_new = True
        else:
            is_new = False

        return {
            "status":    "success",
            "farmer_id": farmer_id,
            "name":      name,
            "email":     email,
            "is_new":    is_new,   # frontend redirects to setup if True
        }

    except ImportError:
        raise HTTPException(
            status_code=503,
            detail="firebase-admin not installed. Run: pip install firebase-admin"
        )
    except Exception as e:
        logger.error(f"Google auth error: {e}")
        raise HTTPException(status_code=401, detail=f"Google auth failed: {str(e)}")


# ── Core endpoints ────────────────────────────────────────────────────────────

@app.get("/health")
def health_check():
    return {
        "status":              "healthy",
        "timestamp":           datetime.now().isoformat(),
        "models_loaded":       len(model_service.sessions) > 0,
        "version":             "3.0.0",
        "supported_languages": translation_service.get_supported_languages(),
    }


@app.get("/languages")
def get_languages():
    return {
        "supported_languages": translation_service.get_supported_languages(),
        "default": "en"
    }


@app.post("/predict")
async def predict(
    file:           UploadFile       = File(...),
    farmer_id:      str              = Form(...),
    district:       Optional[str]    = Form(None),
    language:       str              = Form("en"),
    generate_voice: bool             = Form(False),
    duration_days:  Optional[int]    = Form(0),
    affected_part:  Optional[str]    = Form("Unknown"),
    run_severity:   bool             = Form(True),
):
    """
    Predict disease + run severity analysis.
    Accepts duration_days and affected_part for richer context.
    """
    validate_image(file.filename)

    file_id     = f"{uuid.uuid4()}_{file.filename}"
    upload_path = os.path.join(BASE_DIR, "uploads", file_id)
    with open(upload_path, "wb") as buf:
        shutil.copyfileobj(file.file, buf)

    try:
        with Image.open(upload_path) as img:
            img_rgb      = img.convert("RGB")
            input_tensor = preprocess_image(img_rgb)

            # ── Disease detection ──
            disease, confidence, status = model_service.predict(input_tensor)

            # ── Context ──
            variety = variety_service.get_variety(district) if district else "Unknown"
            season  = get_current_season()

            # ── Severity ──
            severity_data = {}
            if run_severity:
                severity_data = analyse_severity(img_rgb, disease, include_mask=True)

            # ── Recommendation ──
            recommendation_en = generate_recommendation(disease, district)

            # ── Translation ──
            if language != "en":
                disease_out   = translation_service.translate(disease, language)
                rec_out       = translation_service.translate(recommendation_en, language)
                sev_level_out = translation_service.translate(
                    severity_data.get("severity_level", ""), language
                ) if severity_data else ""
            else:
                disease_out   = disease
                rec_out       = recommendation_en
                sev_level_out = severity_data.get("severity_level", "")

            # ── Voice ──
            voice_url = ""
            if generate_voice:
                voice_text = f"{disease_out}. {rec_out}"
                vpath = text_to_speech(voice_text, language)
                if vpath:
                    voice_url = f"/files/voice/{os.path.basename(vpath)}"

            # ── Save to DB ──
            diag_data = {
                "farmer_id":     farmer_id,
                "image_path":    upload_path,
                "disease":       disease,
                "confidence":    confidence,
                "status":        status,
                "location":      district or "Unknown",
                "language":      language,
                "recommendation":recommendation_en,
                "duration_days": duration_days or 0,
                "affected_part": affected_part or "Unknown",
                "severity_pct":  severity_data.get("severity_percentage", 0.0),
            }
            diagnosis_id = save_diagnosis(diag_data)

            response = {
                "diagnosis_id":  diagnosis_id,
                "disease":       disease_out,
                "disease_en":    disease,
                "confidence":    round(confidence, 4),
                "status":        status,
                "recommendation":rec_out,
                "variety":       variety,
                "season":        season,
                "location_detected": district,
                "language":      language,
                "duration_days": duration_days,
                "affected_part": affected_part,
            }

            if severity_data and severity_data.get("success"):
                response["severity"] = {
                    "percentage":   severity_data["severity_percentage"],
                    "level":        sev_level_out or severity_data["severity_level"],
                    "level_en":     severity_data["severity_level"],
                    "lesion_pixels":severity_data["lesion_pixels"],
                    "leaf_pixels":  severity_data["leaf_pixels"],
                    "mask_base64":  severity_data.get("mask_base64", ""),
                }

            if voice_url:
                response["voice_url"] = voice_url

            return response

    except Exception as e:
        logger.error(f"Predict error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/severity")
async def severity_only(file: UploadFile = File(...), disease: str = Form("Unknown")):
    """
    Run severity analysis on an existing image without re-running disease detection.
    Useful for re-analysis of already-scanned images.
    """
    validate_image(file.filename)
    try:
        img = Image.open(file.file).convert("RGB")
        result = analyse_severity(img, disease, include_mask=True)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat")
async def chat(data: ChatRequest):
    """
    Conversational agent with full farmer context.
    Translates question → English → Groq LLM → translates back.
    Includes: disease, confidence, duration, affected_part, severity, variety, season.
    """
    if not data.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    logger.info(
        f"Chat request — farmer={data.farmer_id}, "
        f"disease={data.disease}, lang={data.language}, "
        f"duration={data.duration_days}d, part={data.affected_part}"
    )

    # Translate question to English for LLM
    question_en = translation_service.translate_to_english(data.question, data.language)

    season = data.season if data.season not in ("Unknown", None, "") else get_current_season()

    result = ask_groq(
        question        = question_en,
        disease         = data.disease,
        confidence      = data.confidence,
        variety         = data.variety,
        season          = season,
        language        = data.language,
        duration_days   = data.duration_days or 0,
        affected_part   = data.affected_part or "Unknown",
        district        = data.district or "Unknown",
        severity_pct    = data.severity_pct or 0.0,
        severity_level  = data.severity_level or "unknown",
    )

    answer = result["answer"]
    source = result["source"]

    voice_url = ""
    if data.generate_voice:
        vpath = text_to_speech(answer, data.language)
        if vpath:
            voice_url = f"/files/voice/{os.path.basename(vpath)}"

    logger.info(f"Chat response — source={source}, lang={data.language}")

    return {
        "answer":    answer,
        "language":  data.language,
        "source":    source,
        "voice_url": voice_url,
    }


@app.post("/voice")
async def generate_voice_endpoint(
    text:     str = Form(...),
    language: str = Form("en")
):
    if not text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty.")
    vpath = text_to_speech(text, language)
    if not vpath:
        raise HTTPException(status_code=500, detail="Voice generation failed.")
    return {
        "voice_url":   f"/files/voice/{os.path.basename(vpath)}",
        "language":    language,
        "text_length": len(text),
    }


@app.post("/feedback")
def submit_feedback(data: FeedbackRequest):
    try:
        fid = save_feedback(data.dict())
        return {"status": "success", "feedback_id": fid}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/history/{farmer_id}")
def get_history(farmer_id: str, limit: int = 20):
    try:
        history = get_farmer_history(farmer_id, limit=limit)
        return {"farmer_id": farmer_id, "history": history, "count": len(history)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/farmer/{farmer_id}")
def get_farmer_profile(farmer_id: str):
    farmer = get_farmer(farmer_id)
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found.")
    return farmer
