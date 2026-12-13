# app/rag.py
import requests
import logging
from sqlalchemy.orm import Session
from app.semantic_search import semantic_search
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Get Ollama settings
host = settings.OLLAMA_HOST.rstrip("/") if settings.OLLAMA_HOST else "http://localhost:11434"
OLLAMA_URL = f"{host}/api/generate"
OLLAMA_MODEL = settings.OLLAMA_MODEL or "qwen2.5:7b"

def ask_question(db: Session, question: str, top_k: int = 5) -> dict:
    # 1. Semantic search
    search_result = semantic_search(db, question, top_k=top_k)
    articles = search_result.get("results", [])
    has_relevant = len(articles) > 0 and articles[0].get("score", 0) > 0.2

    # 2. Context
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

    # 3. Prompt
    if has_relevant:
        prompt = f"You are a news assistant. Answer the question based ONLY on the provided articles. Cite sources using [1], [2].\n\nArticles:\n{context}\nQuestion: {question}\nAnswer:"
    else:
        prompt = f"You are a helpful AI assistant. Answer the question.\n\nQuestion: {question}\nAnswer:"

    # 4. Call Ollama
    answer = None
    try:
        logger.info(f"Calling Ollama ({OLLAMA_MODEL})...")
        resp = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.3, "num_predict": 500} 
            },
            timeout=120
        )
        
        if resp.status_code == 200:
            answer = resp.json().get("response", "").strip()
            logger.info("✅ Ollama response received.")
        else:
            error_msg = f"Ollama Error {resp.status_code}: {resp.text}"
            logger.error(error_msg)
            answer = error_msg
            
    except requests.exceptions.ConnectionError:
        error_msg = f"Could not connect to Ollama at {OLLAMA_URL}. Is Ollama running?"
        logger.error(error_msg)
        answer = error_msg
    except Exception as e:
        error_msg = f"Ollama failed: {str(e)}"
        logger.error(error_msg)
        answer = error_msg

    if not answer:
        answer = "Ollama returned an empty response."

    return {
        "answer": answer,
        "sources": sources,
        "mode": "news" if has_relevant else "general"
    }