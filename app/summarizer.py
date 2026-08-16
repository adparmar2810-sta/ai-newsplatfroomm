# app/summarizer.py

from app.config import get_settings
from groq import Groq

settings = get_settings()
client = Groq(api_key=settings.GROQ_API_KEY)

def summarize(text: str, target_lang: str = "English") -> dict:
    """
    Summarize text in the specified language.
    target_lang: 'English', 'Hindi', 'Gujarati', 'Tamil', 'Telugu', 'Marathi', 'Bengali', etc.
    """
    # Truncate to avoid token limits
    text = text[:2000] if text else ""
    
    prompt = f"""
    Summarize the following news article in 2-3 crisp sentences.
    IMPORTANT: Write the summary in {target_lang} language.
    
    Article: {text}
    
    Summary ({target_lang}):
    """
    
    try:
        response = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
            max_tokens=200
        )
        summary_text = response.choices[0].message.content.strip()
        return {
            "summary": summary_text,
            "provider": "Groq",
            "language": target_lang
        }
    except Exception as e:
        print(f"Summarization error: {e}")
        return {
            "summary": text[:200] + "...",  # Fallback: truncate
            "provider": "Fallback",
            "language": target_lang
        }