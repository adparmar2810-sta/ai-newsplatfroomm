from app.database import engine
from sqlalchemy import text

with engine.connect() as conn:
    # Drop the broken FTS table
    conn.execute(text("DROP TABLE IF EXISTS articles_fts"))
    conn.commit()

    # Recreate it fresh
    conn.execute(text("""
        CREATE VIRTUAL TABLE articles_fts USING fts5(
            title, summary, content='articles', content_rowid='id'
        )
    """))
    conn.commit()

    # Properly rebuild the index using the official command
    conn.execute(text("INSERT INTO articles_fts(articles_fts) VALUES('rebuild')"))
    conn.commit()

    # Verify
    result = conn.execute(text("SELECT rowid, title FROM articles_fts WHERE articles_fts MATCH 'India'"))
    rows = result.fetchall()
    print("Direct FTS match count after rebuild:", len(rows))
    for r in rows[:5]:
        print(r)