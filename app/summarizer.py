# app/summarizer.py

from app.config import get_settings
import requests

settings = get_settings()

def summarize(text: str, target_lang: str = "English") -> dict:
    """
    Summarize text in the specified language using local Ollama.
    """
    if not text:
        text = ""
        
    # Truncate to avoid token limits
    text = text[:2000]
    
    prompt = f"""
    Summarize the following news article in 2-3 crisp sentences.
    IMPORTANT: Write the summary in {target_lang} language.
    
    Article: {text}
    
    Summary ({target_lang}):
    """
    
    host = settings.OLLAMA_HOST.rstrip("/") if settings.OLLAMA_HOST else "http://localhost:11434"
    url = f"{host}/api/generate"
    
    try:
        resp = requests.post(
            url,
            json={
                "model": settings.OLLAMA_MODEL or "qwen2.5:7b",
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.5, "num_predict": 200}
            },
            timeout=60
        )
        
        if resp.status_code == 200:
            summary_text = resp.json().get("response", "").strip()
            return {
                "summary": summary_text,
                "provider": "Ollama",
                "language": target_lang
            }
        else:
            return {
                "summary": text[:200] + "...",
                "provider": f"Fallback (HTTP {resp.status_code})",
                "language": target_lang
            }
            
    except Exception as e:
        print(f"Summarization error: {e}")
        return {
            "summary": text[:200] + "...",
            "provider": "Fallback (Connection Error)",
            "language": target_lang
        }