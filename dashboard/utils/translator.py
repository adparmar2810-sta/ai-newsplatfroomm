# dashboard/utils/translate_article.py

import translators as ts
import logging

logger = logging.getLogger(__name__)

# Language code mapping (your existing mapping is fine)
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
    Returns original text if all fail.
    """
    if not text or dest_lang == "en":
        return text

    # Try Bing first (best for Indian languages)
    try:
        result = ts.bing(text, from_language=src_lang, to_language=dest_lang)
        if result and result != text:
            return result
    except Exception as e:
        logger.debug(f"Bing translation failed: {e}")

    # Fallback to Google
    try:
        result = ts.google(text, from_language=src_lang, to_language=dest_lang)
        if result and result != text:
            return result
    except Exception as e:
        logger.debug(f"Google translation failed: {e}")

    # Final fallback: MyMemory
    try:
        result = ts.mymemory(text, from_language=src_lang, to_language=dest_lang)
        if result and result != text:
            return result
    except Exception as e:
        logger.debug(f"MyMemory translation failed: {e}")

    # If all fail, return original
    return text


def translate_article(article: dict, target_lang: str) -> dict:
    """
    Translates title and summary of a single article.
    Preserves original fields and adds a 'translated' flag.
    """
    translated = article.copy()
    if target_lang != "en":
        translated["title"] = translate_text(article.get("title", ""), target_lang)
        translated["summary"] = translate_text(article.get("summary", ""), target_lang)
        translated["translated"] = True
    else:
        translated["translated"] = False
    return translated


# Optional: batch translate multiple articles (first 15)
def translate_articles_batch(articles, target_lang):
    """
    Translates titles of first 15 articles.
    Returns a list of (original_title, translated_title).
    """
    if not articles or not target_lang or target_lang == "en":
        return [(a.get("title", ""), a.get("title", "")) for a in articles[:15]]
    
    result = []
    for article in articles[:15]:
        original = article.get("title", "")
        translated = translate_text(original, target_lang)
        result.append((original, translated))
    return result