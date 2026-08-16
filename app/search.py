# app/search.py
from sqlalchemy import text
from sqlalchemy.orm import Session

def sanitize_fts_query(query: str) -> str:
    query = query.replace("'", "''")
    return f'"{query}"'

def search_articles(db: Session, query: str, limit: int = 20):
    if not query or len(query.strip()) < 2:
        return []
    safe_query = sanitize_fts_query(query)
    sql = text("""
        SELECT a.id, a.title, a.link, a.summary, a.source, a.published
        FROM articles a
        JOIN articles_fts f ON a.id = f.rowid
        WHERE articles_fts MATCH :query
        ORDER BY rank
        LIMIT :limit
    """)
    return db.execute(sql, {"query": safe_query, "limit": limit}).fetchall()

def setup_fts(engine):
    with engine.connect() as conn:
        conn.execute(text("DROP TABLE IF EXISTS articles_fts;"))
        conn.execute(text("""
            CREATE VIRTUAL TABLE articles_fts USING fts5(
                title,
                summary,
                source,
                content=articles
            );
        """))
        conn.commit()
        print("✅ FTS table created")