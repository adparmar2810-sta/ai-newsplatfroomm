from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, Table
from datetime import datetime
from app.database import Base


class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(500))

    link = Column(String(1000), unique=True)

    summary = Column(Text)

    source = Column(String(200))

    published = Column(DateTime, default=datetime.utcnow)

    category = Column(String(50), default="Uncategorized")

    # ✅ Region column for regional news detection
    region = Column(String(20), default="World")

    # Sentiment columns
    sentiment = Column(String(20), default="Neutral")
    sentiment_score = Column(Float, default=0.0)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    username = Column(String(100), unique=True, index=True)

    email = Column(String(200), unique=True, index=True)

    hashed_password = Column(String(255))

    is_admin = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)


# Full-Text Search Virtual Table
articles_fts = Table(
    "articles_fts",
    Base.metadata,

    Column("id", Integer),

    Column("title", String),

    Column("summary", Text),

    Column("source", String),

    extend_existing=True,
)