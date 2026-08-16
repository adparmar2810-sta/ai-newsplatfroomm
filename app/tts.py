# app/tts.py

from gtts import gTTS
import os
from datetime import datetime

# Map language names to gTTS language codes
LANG_MAP_TTS = {
    "en": "en",
    "hi": "hi",   # Hindi
    "gu": "gu",   # Gujarati
    "ta": "ta",   # Tamil
    "te": "te",   # Telugu
    "ml": "ml",   # Malayalam
    "mr": "mr",   # Marathi
    "bn": "bn",   # Bengali
    "kn": "kn",   # Kannada
    "pa": "pa",   # Punjabi
    "or": "or",   # Odia
}

def generate_audio(text: str, lang_code: str = "en") -> str:
    """
    Convert text to speech and save as MP3.
    Returns the file path.
    """
    os.makedirs("data/audio", exist_ok=True)
    
    tts_lang = LANG_MAP_TTS.get(lang_code, "en")
    
    try:
        tts = gTTS(text=text[:500], lang=tts_lang, slow=False)  # Limit to 500 chars
        filename = f"data/audio/article_{datetime.now().strftime('%Y%m%d%H%M%S')}.mp3"
        tts.save(filename)
        return filename
    except Exception as e:
        print(f"TTS error: {e}")
        return None