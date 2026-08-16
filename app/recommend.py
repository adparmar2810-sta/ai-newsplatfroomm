# app/recommend.py

from app.models import Article
from app.semantic_search import semantic_search

def get_recommendations(user_id: int, db, limit: int = 5):
    """
    Get personalized recommendations.
    Currently returns the latest 5 articles as a fallback.
    Can be extended with real user history.
    """
    # For now, return the latest articles
    # In future, you can use user's reading history + semantic search
    latest = db.query(Article).order_by(Article.id.desc()).limit(limit).all()
    return latest