"""
app/translation/translator.py
Translation service supporting 6 languages:
English (en), Hindi (hi), Marathi (mr), Bengali (bn), Tamil (ta), Malayalam (ml)
Uses deep-translator (GoogleTranslator) — free, no API key needed.
"""

import logging
from deep_translator import GoogleTranslator

logger = logging.getLogger(__name__)

# Supported languages: code -> Google Translate language name
SUPPORTED_LANGUAGES = {
    "en": "english",
    "hi": "hindi",
    "mr": "marathi",
    "bn": "bengali",
    "ta": "tamil",
    "ml": "malayalam"
}

# Human-readable display names
LANGUAGE_DISPLAY = {
    "en": "English",
    "hi": "हिन्दी",
    "mr": "मराठी",
    "bn": "বাংলা",
    "ta": "தமிழ்",
    "ml": "മലയാളം"
}


class TranslationService:
    """Handles translation between English and 6 Indian languages."""

    def translate(self, text: str, target_lang: str, source_lang: str = "en") -> str:
        """
        Translate text to target language.

        Args:
            text:        Text to translate
            target_lang: Target language code (en/hi/mr/bn/ta/ml)
            source_lang: Source language code (default: en)

        Returns:
            Translated string, or original text if translation fails.
        """
        if not text or not text.strip():
            return text

        if target_lang == source_lang or target_lang == "en":
            return text

        if target_lang not in SUPPORTED_LANGUAGES:
            logger.warning(f"Unsupported language: {target_lang}. Returning English.")
            return text

        try:
            target = SUPPORTED_LANGUAGES[target_lang]
            source = SUPPORTED_LANGUAGES.get(source_lang, "english")
            translated = GoogleTranslator(source=source, target=target).translate(text)
            return translated if translated else text
        except Exception as e:
            logger.error(f"Translation failed ({source_lang}->{target_lang}): {e}")
            return text  # Graceful fallback to original

    def translate_to_english(self, text: str, source_lang: str) -> str:
        """
        Translate any supported language text back to English.
        Used before sending farmer questions to Groq.
        """
        if source_lang == "en" or source_lang not in SUPPORTED_LANGUAGES:
            return text
        return self.translate(text, target_lang="en", source_lang=source_lang)

    def get_supported_languages(self) -> dict:
        """Return dict of supported language codes and display names."""
        return LANGUAGE_DISPLAY.copy()


# Singleton instance
translation_service = TranslationService()