# dashboard/utils/translate_article.py

import translators as ts
import logging

logger = logging.getLogger(__name__)

# Language mapping remains the same
REGION_LANG = {
    "Gujarat": "gu",
    "India": "hi",
    "World": "en",
    "Maharashtra": "mr",
    "Tamil Nadu": "ta",
    "Kerala": "ml",
    "Karnataka": "kn",
    "Andhra Pradesh": "te",
    "Telangana": "te",
    "Delhi": "hi",
    "West Bengal": "bn",
    "Uttar Pradesh": "hi",
}

def translate_text(text: str, dest_lang: str, src_lang: str = "en") -> str:
    """
    Translate text using multiple fallback engines.
    Uses `translators` library with explicit engine selection.
    """
    if not text or dest_lang == "en":
        return text

    # Try Bing
    try:
        result = ts.translate_text(
            text,
            translator='bing',
            from_language=src_lang,
            to_language=dest_lang
        )
        if result and result != text:
            return result
    except Exception as e:
        logger.debug(f"Bing translation failed: {e}")

    # Try Google
    try:
        result = ts.translate_text(
            text,
            translator='google',
            from_language=src_lang,
            to_language=dest_lang
        )
        if result and result != text:
            return result
    except Exception as e:
        logger.debug(f"Google translation failed: {e}")

    # Try MyMemory
    try:
        result = ts.translate_text(
            text,
            translator='mymemory',
            from_language=src_lang,
            to_language=dest_lang
        )
        if result and result != text:
            return result
    except Exception as e:
        logger.debug(f"MyMemory translation failed: {e}")

    # If all fail, return original
    return text

# The rest of the file (translate_article, translate_articles_batch) stays the same