from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
import os

from app.database import engine, Base, get_db
from app.models import Article, User
from app.rss_ingest import fetch_and_store
from app.summarizer import summarize
from app.schemas import UserCreate, UserLogin, Token
from app.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
)
from app.search import setup_fts, search_articles
from app.knowledge_graph import (
    build_graph_from_articles,
    get_graph,
    get_entity_connections,
)
from app.semantic_search import (
    build_semantic_index,
    semantic_search,
)
from app.rag import ask_question
from app.scheduler import start_scheduler
from app.video_generator import generate_video
from app.uploader import upload_all
from app.tts import generate_audio
from app.recommend import get_recommendations

class AskRequest(BaseModel):
    question: str
    history: list = None

Base.metadata.create_all(bind=engine)
setup_fts(engine)
start_scheduler(interval_seconds=120)

app = FastAPI(
    title="AI News Platform",
    version="0.2.0",
    description="Self Hosted AI News Intelligence Platform",
)

os.makedirs("data/videos", exist_ok=True)
app.mount("/videos", StaticFiles(directory="data/videos"), name="videos")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"status": "running", "project": "AI News Platform", "version": "0.2.0"}

@app.post("/register", response_model=Token)
def register(user: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(
        (User.username == user.username) | (User.email == user.email)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username or email already registered")
    new_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hash_password(user.password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    token = create_access_token({"sub": new_user.username})
    return {"access_token": token}

@app.post("/login", response_model=Token)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == credentials.username).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    if not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_access_token({"sub": user.username})
    return {"access_token": token}

@app.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "is_admin": current_user.is_admin,
    }

@app.post("/ingest")
def ingest(db: Session = Depends(get_db)):
    count = fetch_and_store(db)
    return {"added": count}

@app.get("/api/v1/articles")
@app.get("/articles")
def list_articles(limit: int = 500, db: Session = Depends(get_db)):
    return db.query(Article).order_by(Article.id.desc()).limit(limit).all()

@app.post("/summarize/{article_id}")
def summarize_article(article_id: int, db: Session = Depends(get_db)):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    text = f"{article.title}\n\n{article.summary}"
    result = summarize(text)
    return {
        "article_id": article.id,
        "title": article.title,
        "summary": result["summary"],
        "provider": result["provider"],
    }

# ✅ FIXED: /search endpoint with safe JSON serialization
@app.get("/search")
def search(q: str, db: Session = Depends(get_db)):
    q = q.strip()
    if len(q) < 2:
        return {"query": q, "count": 0, "results": []}

    results = search_articles(db, q)   # list of Article objects

    # Convert each Article to a plain dictionary (only the fields needed by frontend)
    results_data = []
    for article in results:
        results_data.append({
            "id": article.id,
            "title": article.title,
            "summary": article.summary,
            "link": article.link,
            "source": article.source,
            "published": article.published.isoformat() if article.published else None,
            "region": article.region,
            "category": article.category,
            "sentiment": article.sentiment,
            "sentiment_score": article.sentiment_score,
        })

    return {"query": q, "count": len(results_data), "results": results_data}

@app.post("/graph/build")
def build_graph(db: Session = Depends(get_db)):
    stats = build_graph_from_articles(db)
    return {"message": "Knowledge graph built", **stats}

@app.get("/graph")
def graph():
    return get_graph()

@app.get("/graph/entity/{entity_name}")
def entity(entity_name: str):
    return get_entity_connections(entity_name.strip())

@app.post("/semantic-search/build")
def semantic_build(db: Session = Depends(get_db)):
    return build_semantic_index(db)

@app.get("/semantic-search")
def semantic(q: str, db: Session = Depends(get_db)):
    q = q.strip()
    if len(q) < 2:
        return {"query": q, "count": 0, "results": [], "message": "Query too short."}
    result = semantic_search(db, q)
    if isinstance(result, dict):
        result["query"] = q
        result["count"] = len(result.get("results", []))
    return result

# ✅ FIXED: /ask endpoint - removed history argument
@app.post("/ask")
def ask(request: AskRequest, db: Session = Depends(get_db)):
    question = request.question
    if not question or len(question.strip()) < 3:
        return {"answer": "Question too short. Please ask a longer question.", "sources": [], "mode": "error"}
    result = ask_question(db, question.strip())
    return result

@app.post("/generate-video/{article_id}")
def generate_and_upload(article_id: int, db: Session = Depends(get_db)):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    os.makedirs("data/videos", exist_ok=True)
    video_path = f"data/videos/{article_id}.mp4"
    generate_video(
        article={"title": article.title, "summary": article.summary, "link": article.link},
        watermark_text=os.getenv("CHANNEL_NAME", "AI News"),
        output_path=video_path
    )
    config = {
        "youtube": os.getenv("YOUTUBE_ENABLED", "false").lower() == "true",
        "instagram": {"username": os.getenv("INSTAGRAM_USERNAME"), "password": os.getenv("INSTAGRAM_PASSWORD")}
        if os.getenv("INSTAGRAM_USERNAME") else None,
        "facebook": {"page_access_token": os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN")}
        if os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN") else None
    }
    results = upload_all(video_path, article.__dict__, config)
    return {
        "message": "Video generated and upload attempted",
        "article_id": article_id,
        "video_path": video_path,
        "upload_results": results
    }

@app.post("/summarize/{article_id}/lang")
def summarize_article_lang(article_id: int, lang: str = "English", db: Session = Depends(get_db)):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    text = f"{article.title}\n\n{article.summary}"
    result = summarize(text, target_lang=lang)
    return {
        "article_id": article.id,
        "title": article.title,
        "original_summary": article.summary,
        "translated_summary": result["summary"],
        "language": result["language"],
        "provider": result["provider"]
    }

@app.get("/audio/{article_id}")
def get_audio(article_id: int, lang: str = "en", db: Session = Depends(get_db)):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    text = f"{article.title}. {article.summary}"
    audio_path = generate_audio(text, lang)
    if not audio_path or not os.path.exists(audio_path):
        raise HTTPException(status_code=500, detail="Failed to generate audio")
    return FileResponse(audio_path, media_type="audio/mpeg", filename=f"news_{article_id}.mp3")

@app.get("/api/v1/recommendations")
def recommendations(limit: int = 5, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    recs = get_recommendations(current_user.id, db, limit)
    return recs

@app.get("/api/v1/category/{category}")
def get_by_category(category: str, limit: int = 20, db: Session = Depends(get_db)):
    articles = db.query(Article).filter(Article.category == category).order_by(Article.id.desc()).limit(limit).all()
    return {"category": category, "count": len(articles), "articles": articles}

@app.get("/api/v1/category-stats")
def get_category_stats(db: Session = Depends(get_db)):
    stats = db.query(Article.category, func.count(Article.id)).group_by(Article.category).all()
    return {"stats": [{"category": row[0] or "Uncategorized", "count": row[1]} for row in stats]}