# app/rag.py
import requests
import logging
from sqlalchemy.orm import Session
from app.semantic_search import semantic_search
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

OLLAMA_URL = f"{settings.OLLAMA_HOST}/api/generate"
OLLAMA_MODEL = settings.OLLAMA_MODEL

_groq_client = None

def get_groq_client():
    global _groq_client
    if _groq_client is None and settings.GROQ_API_KEY:
        try:
            from groq import Groq
            _groq_client = Groq(api_key=settings.GROQ_API_KEY)
            logger.info("✅ Groq client initialized.")
        except ImportError:
            logger.warning("Groq not installed.")
        except Exception as e:
            logger.warning(f"Groq init failed: {e}")
    return _groq_client

def ask_question(db: Session, question: str, top_k: int = 5) -> dict:
    # 1. Semantic search
    search_result = semantic_search(db, question, top_k=top_k)
    articles = search_result.get("results", [])
    has_relevant = len(articles) > 0 and articles[0].get("score", 0) > 0.2

    # 2. Context & sources
    context = ""
    sources = []
    if has_relevant:
        for i, a in enumerate(articles[:5]):
            context += f"[{i+1}] Title: {a['title']}\nSummary: {a['summary']}\n\n"
            sources.append({
                "title": a["title"],
                "source": a.get("source", "Unknown"),
                "score": a.get("score", 0)
            })
    else:
        context = "No relevant news found."

    # 3. System prompt
    if has_relevant:
        system_prompt = "You are a news assistant. Answer based ONLY on provided articles. Cite sources with [1], [2]. If not enough info, say so clearly."
        user_prompt = f"Articles:\n{context}\nQuestion: {question}\nAnswer:"
    else:
        system_prompt = "You are a helpful AI assistant. Answer using your general knowledge."
        user_prompt = f"Question: {question}\nAnswer:"

    # 4. Try Groq (primary)
    answer = None
    client = get_groq_client()
    if client:
        try:
            response = client.chat.completions.create(
                model=settings.GROQ_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                max_tokens=1000
            )
            answer = response.choices[0].message.content.strip()
            logger.info("✅ Groq response received.")
        except Exception as e:
            logger.warning(f"Groq failed: {e}. Falling back to Ollama.")

    # 5. Fallback to Ollama
    if not answer:
        try:
            resp = requests.post(
                OLLAMA_URL,
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": f"{system_prompt}\n\n{user_prompt}",
                    "stream": False,
                    "options": {"temperature": 0.3, "max_tokens": 1000}
                },
                timeout=60
            )
            if resp.status_code == 200:
                answer = resp.json().get("response", "").strip()
                logger.info("✅ Ollama fallback response.")
            else:
                answer = f"Ollama error: {resp.status_code}"
        except Exception as e:
            logger.error(f"Ollama failed: {e}")
            answer = "Both Groq and Ollama failed. Please try again."

    if not answer:
        answer = "I couldn't generate a response. Please try again."

    return {
        "answer": answer,
        "sources": sources,
        "mode": "news" if has_relevant else "general"
    }