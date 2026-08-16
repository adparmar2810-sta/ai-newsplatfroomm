# app/api_ingest.py (UPDATED)

import requests
from app.config import get_settings
from app.database import SessionLocal
from app.models import Article
from datetime import datetime
import hashlib
from app.tagger import tag_article  # <-- NEW IMPORT

settings = get_settings()

def fetch_knowivate():
    """Fetch India news from Knowivate (no API key)"""
    try:
        resp = requests.get('https://news.knowivate.com/api/latest', timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            return data.get('articles', [])
    except Exception as e:
        print(f"Knowivate error: {e}")
    return []

def fetch_github_news():
    """Fetch headlines from GitHub open-source API"""
    try:
        resp = requests.get(settings.GITHUB_NEWS_URL, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            return data.get('articles', [])
    except Exception as e:
        print(f"GitHub News error: {e}")
    return []

def fetch_currents(query="news", language="en"):
    """Fetch global news from Currents API"""
    if not settings.CURRENTS_API_KEY:
        return []
    url = f"https://api.currentsapi.services/v1/latest-news?apiKey={settings.CURRENTS_API_KEY}&language={language}"
    try:
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            return data.get('news', [])
    except Exception as e:
        print(f"Currents error: {e}")
    return []

def save_api_articles(articles, source):
    """Save articles to DB (deduplicated by title hash) with auto-tagging"""
    db = SessionLocal()
    count = 0
    for item in articles:
        title = item.get('title') or item.get('headline') or ''
        if not title:
            continue
        hash_id = hashlib.md5(title.encode()).hexdigest()
        existing = db.query(Article).filter(Article.title_hash == hash_id).first()
        if existing:
            continue

        summary = item.get('description') or item.get('summary') or title
        link = item.get('url') or item.get('link') or ''

        # ===== NEW: Auto-Tag the article =====
        category = tag_article(title, summary)

        article = Article(
            title=title,
            summary=summary,
            link=link,
            source=source,
            published_at=datetime.now(),
            title_hash=hash_id,
            region='Global' if source != 'Knowivate' else 'India',
            category=category,  # <-- Store the tag
        )
        db.add(article)
        count += 1
    db.commit()
    db.close()
    return count

def ingest_api_sources():
    """Master function to call all API sources"""
    total = 0
    if settings.KNOWIVATE_ENABLED:
        articles = fetch_knowivate()
        if articles:
            total += save_api_articles(articles, "Knowivate")
    if settings.GITHUB_NEWS_ENABLED:
        articles = fetch_github_news()
        if articles:
            total += save_api_articles(articles, "GitHub")
    if settings.CURRENTS_API_KEY:
        articles = fetch_currents()
        if articles:
            total += save_api_articles(articles, "Currents")
    return total