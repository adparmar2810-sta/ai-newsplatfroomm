import os
import traceback
import requests
import re
from typing import Optional, List

from dotenv import load_dotenv
load_dotenv(encoding="utf-8-sig")

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel

from app.database import engine, Base, get_db
from app.models import Article, User
from app.rss_ingest import fetch_and_store
from app.summarizer import summarize
from app.schemas import UserCreate, UserLogin, Token
from app.auth import hash_password, verify_password, create_access_token, get_current_user
from app.search import setup_fts, search_articles
from app.knowledge_graph import build_graph_from_articles, get_graph, get_entity_connections
from app.semantic_search import build_semantic_index, semantic_search
from app.rag import ask_question
from app.scheduler import start_scheduler
from app.video_generator import generate_video
from app.uploader import upload_all
from app.tts import generate_audio
from app.recommend import get_recommendations
from app.config import get_settings

settings = get_settings()

class AskRequest(BaseModel):
    question: str
    history: Optional[list] = None

def to_iso(value):
    if not value: return None
    if hasattr(value, "isoformat"): return value.isoformat()
    return str(value)

def field(obj, name, default=None):
    if isinstance(obj, dict): return obj.get(name, default)
    return getattr(obj, name, default)

Base.metadata.create_all(bind=engine)
setup_fts(engine)
start_scheduler(interval_seconds=120)

app = FastAPI(title="AI News Platform", version="0.2.0")

os.makedirs("data/videos", exist_ok=True)
app.mount("/videos", StaticFiles(directory="data/videos"), name="videos")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/")
def root():
    return {"status": "running", "project": "AI News Platform", "version": "0.2.0"}

@app.post("/register", response_model=Token)
def register(user: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter((User.username == user.username) | (User.email == user.email)).first():
        raise HTTPException(status_code=400, detail="Username or email already registered")
    new_user = User(username=user.username, email=user.email, hashed_password=hash_password(user.password))
    db.add(new_user)
    db.commit()
    return {"access_token": create_access_token({"sub": new_user.username})}

@app.post("/login", response_model=Token)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == credentials.username).first()
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"access_token": create_access_token({"sub": user.username})}

@app.post("/ingest")
def ingest(db: Session = Depends(get_db)):
    return {"added": fetch_and_store(db)}

@app.get("/api/v1/articles")
@app.get("/articles")
def list_articles(limit: int = 500, db: Session = Depends(get_db)):
    return db.query(Article).order_by(Article.id.desc()).limit(limit).all()

@app.get("/search")
def search(q: str, region: Optional[str] = None, db: Session = Depends(get_db)):
    q = q.strip()
    if len(q) < 2: return {"query": q, "count": 0, "results": [], "ai_summary": ""}

    results = search_articles(db, q)
    is_semantic = False

    if not results:
        try:
            sem_res = semantic_search(db, q)
            if isinstance(sem_res, dict):
                results = sem_res.get("results", [])
            elif isinstance(sem_res, list):
                results = sem_res
            is_semantic = True
        except Exception as e:
            print(f"Semantic Search failed: {e}")

    results_data = []
    for article in results:
        results_data.append({
            "id": field(article, "id"), "title": field(article, "title"),
            "summary": field(article, "summary"), "link": field(article, "link"),
            "source": field(article, "source"), "published": to_iso(field(article, "published")),
            "region": field(article, "region"), "category": field(article, "category"),
            "sentiment": field(article, "sentiment"), "sentiment_score": field(article, "sentiment_score"),
        })

    ai_summary = ""
    if results_data:
        try:
            region_context = f" focused on {region}" if region and region != "All Regions" else ""
            context = "".join([f"- {field(a, 'title')}: {str(field(a, 'summary'))[:200]}\n" for a in results_data[:3]])
            prompt = f"Based on these articles, write a 1-2 sentence answer to the query: '{q}'{region_context}.\n\nArticles:\n{context}\nAnswer:"
            
            host = settings.OLLAMA_HOST.rstrip("/") if settings.OLLAMA_HOST else "http://localhost:11434"
            resp = requests.post(f"{host}/api/generate", json={
                "model": settings.OLLAMA_MODEL or "qwen2.5:7b", "prompt": prompt, "stream": False,
                "options": {"num_predict": 100, "temperature": 0.3}
            }, timeout=15)
            
            if resp.status_code == 200: ai_summary = resp.json().get("response", "").strip()
        except Exception as e:
            print(f"AI Summary failed: {e}")

    return {"query": q, "count": len(results_data), "results": results_data, "ai_summary": ai_summary, "is_semantic": is_semantic}

@app.post("/graph/build")
def build_graph(db: Session = Depends(get_db)):
    return {"message": "Knowledge graph built", **build_graph_from_articles(db)}

@app.get("/graph")
def graph(): return get_graph()

@app.get("/graph/entity/{entity_name}")
def entity(entity_name: str): return get_entity_connections(entity_name.strip())

@app.post("/semantic-search/build")
def semantic_build(db: Session = Depends(get_db)): return build_semantic_index(db)

@app.post("/ask")
def ask(request: AskRequest, db: Session = Depends(get_db)):
    try:
        return ask_question(db, request.question.strip())
    except Exception as e:
        traceback.print_exc()
        return {"answer": f"Error: {e}", "sources": [], "mode": "error"}

# ==========================================
# NEW AUDIO ENDPOINT (Using Ollama for Translation)
# ==========================================
LANG_NAMES = {"hi": "Hindi", "gu": "Gujarati", "ta": "Tamil", "te": "Telugu", "ml": "Malayalam", "mr": "Marathi", "bn": "Bengali", "kn": "Kannada", "pa": "Punjabi", "or": "Odia"}

@app.get("/audio/{article_id}")
def get_audio(article_id: int, lang: str = "en", db: Session = Depends(get_db)):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article: 
        raise HTTPException(status_code=404, detail="Article not found")
    
    # Clean HTML and limit size
    raw_text = f"{article.title}. {article.summary}"
    clean_text = re.sub(r"<[^>]+>", " ", raw_text)[:1500]
    
    # Translate using Ollama (No Rate Limits!)
    if lang and lang != "en" and lang in LANG_NAMES:
        target_lang = LANG_NAMES[lang]
        try:
            print(f"⏳ Ollama is translating audio to {target_lang}...")
            prompt = f"Translate the following text into {target_lang}. Output ONLY the translated text, nothing else.\n\nText: {clean_text}"
            
            host = settings.OLLAMA_HOST.rstrip("/") if settings.OLLAMA_HOST else "http://localhost:11434"
            resp = requests.post(f"{host}/api/generate", json={
                "model": settings.OLLAMA_MODEL or "qwen2.5:7b",
                "prompt": prompt, "stream": False,
                "options": {"temperature": 0.3}
            }, timeout=60)
            
            if resp.status_code == 200:
                clean_text = resp.json().get("response", "").strip()
                print(f"✅ Ollama translation successful! Generating {lang} audio.")
            else:
                print(f"❌ Ollama translation failed. Using original text.")
        except Exception as e:
            print(f"❌ Ollama translation error: {e}")

    audio_path = generate_audio(clean_text, lang)
    if not audio_path or not os.path.exists(audio_path): 
        raise HTTPException(status_code=500, detail="Failed to generate audio")
    
    return FileResponse(audio_path, media_type="audio/mpeg", filename=f"news_{article_id}_{lang}.mp3")