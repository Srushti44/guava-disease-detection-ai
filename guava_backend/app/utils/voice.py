"""
app/utils/voice.py
Text-to-speech service using gTTS (Google Text-to-Speech).
Free, lightweight, supports all 6 target languages.
Generates MP3 files saved in uploads/voice/ directory.
"""

import os
import uuid
import logging
from gtts import gTTS
from app.config import BASE_DIR

logger = logging.getLogger(__name__)

# gTTS language codes
GTTS_LANG_MAP = {
    "en": "en",
    "hi": "hi",
    "mr": "mr",
    "bn": "bn",
    "ta": "ta",
    "ml": "ml"
}

VOICE_DIR = os.path.join(BASE_DIR, "uploads", "voice")


def text_to_speech(text: str, language: str = "en") -> str:
    """
    Convert text to speech and save as MP3.

    Args:
        text:     Text to convert
        language: Language code (en/hi/mr/bn/ta/ml)

    Returns:
        Relative file path to the generated MP3, or empty string on failure.
    """
    os.makedirs(VOICE_DIR, exist_ok=True)

    lang_code = GTTS_LANG_MAP.get(language, "en")
    filename = f"{uuid.uuid4()}.mp3"
    filepath = os.path.join(VOICE_DIR, filename)

    try:
        tts = gTTS(text=text, lang=lang_code, slow=False)
        tts.save(filepath)
        logger.info(f"Voice file created: {filepath}")
        # Return relative path for API response
        return f"uploads/voice/{filename}"
    except Exception as e:
        logger.error(f"TTS failed for lang={language}: {e}")
        return ""