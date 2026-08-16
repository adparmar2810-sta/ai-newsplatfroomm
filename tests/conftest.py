import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.main import app
from app.database import get_db
from tests.test_database import (
    engine,
    TestingSessionLocal,
    create_test_database,
    drop_test_database,
)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    # 1. Drop existing test database (including FTS)
    drop_test_database()

    # 2. Create normal tables (articles, users, etc.)
    create_test_database()

    # 3. Create FTS table and triggers manually
    with engine.connect() as conn:
        # Create virtual table
        conn.execute(text("""
            CREATE VIRTUAL TABLE IF NOT EXISTS articles_fts USING fts5(
                title, summary, content='articles', content_rowid='id'
            )
        """))
        # Create triggers
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS articles_ai AFTER INSERT ON articles BEGIN
                INSERT INTO articles_fts(rowid, title, summary)
                VALUES (new.id, new.title, new.summary);
            END
        """))
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS articles_ad AFTER DELETE ON articles BEGIN
                INSERT INTO articles_fts(articles_fts, rowid, title, summary)
                VALUES ('delete', old.id, old.title, old.summary);
            END
        """))
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS articles_au AFTER UPDATE ON articles BEGIN
                INSERT INTO articles_fts(articles_fts, rowid, title, summary)
                VALUES ('delete', old.id, old.title, old.summary);
                INSERT INTO articles_fts(rowid, title, summary)
                VALUES (new.id, new.title, new.summary);
            END
        """))
        # Populate FTS with any existing articles (if any were inserted)
        conn.execute(text("""
            INSERT INTO articles_fts(rowid, title, summary)
            SELECT id, title, summary FROM articles
            WHERE id NOT IN (SELECT rowid FROM articles_fts)
        """))
        conn.commit()

    # 4. Verify FTS table exists
    with engine.connect() as conn:
        result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='articles_fts'"))
        if result.fetchone() is None:
            raise RuntimeError("FTS table 'articles_fts' was NOT created!")
        print("\n✅ articles_fts table verified in test database")

    # 5. Override the database dependency
    app.dependency_overrides[get_db] = override_get_db

    yield

    # 6. Cleanup
    app.dependency_overrides.clear()
    drop_test_database()


client = TestClient(app)