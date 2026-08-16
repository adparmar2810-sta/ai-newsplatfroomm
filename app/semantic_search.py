import os
import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session          # ✅ THIS WAS MISSING
from app.models import Article

MODEL_NAME = "all-MiniLM-L6-v2"
INDEX_FILE = "data/faiss_index.bin"
MAPPING_FILE = "data/faiss_mapping.json"

_model = None


def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def build_semantic_index(db: Session, limit: int = 5000):
    """
    Embed articles and build a FAISS index for semantic search.
    """
    query = db.query(Article).order_by(Article.id.desc())
    if limit and limit > 0:
        articles = query.limit(limit).all()
    else:
        articles = query.all()

    if not articles:
        return {"indexed": 0}

    model = get_model()
    texts = [f"{a.title}. {a.summary or ''}" for a in articles]
    embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
    embeddings = np.array(embeddings).astype("float32")

    faiss.normalize_L2(embeddings)

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)

    os.makedirs("data", exist_ok=True)
    faiss.write_index(index, INDEX_FILE)

    mapping = {str(i): a.id for i, a in enumerate(articles)}
    with open(MAPPING_FILE, "w", encoding="utf-8") as f:
        json.dump(mapping, f)

    return {"indexed": len(articles)}


def semantic_search(db: Session, query: str, top_k: int = 10):
    """
    Perform semantic search using FAISS.
    """
    # ✅ Safety guard
    if top_k is None or top_k < 1:
        top_k = 10

    if not os.path.exists(INDEX_FILE) or not os.path.exists(MAPPING_FILE):
        return {"results": [], "message": "Semantic index not built yet. Call /semantic-search/build first."}

    model = get_model()
    query_vec = model.encode([query], convert_to_numpy=True).astype("float32")
    faiss.normalize_L2(query_vec)

    index = faiss.read_index(INDEX_FILE)
    with open(MAPPING_FILE, "r", encoding="utf-8") as f:
        mapping = json.load(f)

    scores, indices = index.search(query_vec, top_k)

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx == -1:
            continue
        article_id = mapping.get(str(idx))
        if article_id is None:
            continue
        article = db.query(Article).filter(Article.id == article_id).first()
        if article:
            results.append({
                "id": article.id,
                "title": article.title,
                "link": article.link,
                "summary": article.summary,
                "source": article.source,
                "score": float(score),
            })

    return {"results": results}