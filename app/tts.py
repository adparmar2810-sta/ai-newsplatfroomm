# app/tts.py
from gtts import gTTS
import os
import uuid

LANG_MAP_TTS = {
    "en": "en", "hi": "hi", "gu": "gu", "ta": "ta", "te": "te",
    "ml": "ml", "mr": "mr", "bn": "bn", "kn": "kn", "pa": "pa", "or": "or",
}

def generate_audio(text: str, lang_code: str = "en") -> str:
    """
    Convert text to speech and save as MP3.
    """
    os.makedirs("data/audio", exist_ok=True)
    
    # Force the language code to the correct one
    tts_lang = LANG_MAP_TTS.get(lang_code, "en")
    
    try:
        # Generate the speech
        tts = gTTS(text=text, lang=tts_lang, slow=False) 
        # Use uuid for a unique filename so browsers don't cache the old English audio
        filename = f"data/audio/article_{uuid.uuid4().hex}.mp3"
        tts.save(filename)
        return filename
    except Exception as e:
        print(f"TTS error: {e}")
        return None