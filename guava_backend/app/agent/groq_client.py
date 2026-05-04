"""
app/agent/groq_client.py

Groq LLM client — builds rich, context-aware prompts using:
  • Detected disease + confidence
  • Duration of symptoms (days)
  • Affected part (leaves / fruits / both)
  • Guava variety + season + district
  • Severity percentage (from HSV detector)
  • Organic + chemical remedy snippets

Supports 6 Indian languages. Falls back to disease library if Groq is unavailable.
"""

import os
import logging
import requests
from app.agent.prompts import build_prompt, LANGUAGE_NAMES
from app.recommendations.disease_library import get_disease_info

logger = logging.getLogger(__name__)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL   = os.getenv("GROQ_MODEL", "llama3-8b-8192")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")


def ask_groq(
    question: str,
    disease: str,
    confidence: float,
    variety: str       = "Unknown",
    season: str        = "Unknown",
    language: str      = "en",
    duration_days: int = 0,
    affected_part: str = "Unknown",
    district: str      = "Unknown",
    severity_pct: float = 0.0,
    severity_level: str = "unknown",
) -> dict:
    """
    Send farmer question to Groq with full context.

    Returns:
        {"answer": str, "source": "groq" | "fallback"}
    """
    if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
        logger.warning("Groq API key not configured — using fallback.")
        return _fallback_response(disease, language)

    # Fetch remedy info for context
    info     = get_disease_info(disease)
    organic  = info.get("organic_remedy",  "Neem oil spray; maintain orchard hygiene.")
    chemical = info.get("chemical_remedy", "Consult local KVK for approved fungicide.")

    system_prompt, user_prompt = build_prompt(
        question        = question,
        disease         = disease,
        confidence      = confidence,
        variety         = variety,
        season          = season,
        language        = language,
        organic_remedy  = organic,
        chemical_remedy = chemical,
        duration_days   = duration_days,
        affected_part   = affected_part,
        district        = district,
        severity_pct    = severity_pct,
        severity_level  = severity_level,
    )

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type":  "application/json",
    }
    payload = {
        "model":       GROQ_MODEL,
        "messages":    [
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_prompt},
        ],
        "max_tokens":  600,
        "temperature": 0.35,
    }

    try:
        resp = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=20)
        resp.raise_for_status()
        answer = resp.json()["choices"][0]["message"]["content"].strip()
        logger.info(f"Groq OK — disease={disease}, lang={language}, severity={severity_pct}%")
        return {"answer": answer, "source": "groq"}

    except requests.exceptions.Timeout:
        logger.error("Groq timeout.")
    except requests.exceptions.ConnectionError:
        logger.error("Groq connection error.")
    except Exception as e:
        logger.error(f"Groq error: {e}")

    return _fallback_response(disease, language)


def _fallback_response(disease: str, language: str) -> dict:
    """Disease-library-based fallback. Not hardcoded — pulled from CSV."""
    info     = get_disease_info(disease)
    organic  = info.get("organic_remedy",  "No information available.")
    chemical = info.get("chemical_remedy", "No information available.")
    contact  = info.get("contact_info",    "Contact your local KVK office.")

    templates = {
        "en": (f"Detected: {disease}.\n"
               f"Organic: {organic}\n"
               f"Chemical: {chemical}\n"
               f"Help: {contact}"),
        "hi": (f"रोग: {disease}।\n"
               f"जैविक: {organic}\n"
               f"रासायनिक: {chemical}\n"
               f"सहायता: {contact}"),
        "mr": (f"रोग: {disease}.\n"
               f"सेंद्रिय: {organic}\n"
               f"रासायनिक: {chemical}\n"
               f"मदत: {contact}"),
        "bn": (f"রোগ: {disease}।\n"
               f"জৈব: {organic}\n"
               f"রাসায়নিক: {chemical}\n"
               f"সাহায্য: {contact}"),
        "ta": (f"நோய்: {disease}.\n"
               f"இயற்கை: {organic}\n"
               f"வேதியியல்: {chemical}\n"
               f"உதவி: {contact}"),
        "ml": (f"രോഗം: {disease}.\n"
               f"ജൈവ: {organic}\n"
               f"രാസ: {chemical}\n"
               f"സഹായം: {contact}"),
    }
    return {"answer": templates.get(language, templates["en"]), "source": "fallback"}
