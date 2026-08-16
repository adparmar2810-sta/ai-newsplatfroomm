# app/config.py

import os
from typing import Optional, List
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./data/news.db"

    # RSS FEEDS (main)
    RSS_FEEDS: str = ""
    
    # Regional feeds
    GUJARAT_RSS_FEED: Optional[str] = None
    MAHARASHTRA_RSS_FEED: Optional[str] = None
    TAMILNADU_RSS_FEED: Optional[str] = None
    KERALA_RSS_FEED: Optional[str] = None
    KARNATAKA_RSS_FEED: Optional[str] = None
    TELANGANA_RSS_FEED: Optional[str] = None
    ANDHRAPRADESH_RSS_FEED: Optional[str] = None
    DELHI_RSS_FEED: Optional[str] = None
    WESTBENGAL_RSS_FEED: Optional[str] = None
    UTTARPRADESH_RSS_FEED: Optional[str] = None

    # Free APIs
    CURRENTS_API_KEY: str = ""
    KNOWIVATE_ENABLED: bool = False
    GITHUB_NEWS_ENABLED: bool = False
    GITHUB_NEWS_URL: str = ""

    # AI / LLM (Ollama)
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    OLLAMA_MODEL: str = "qwen2.5:7b"
    OLLAMA_HOST: str = "http://localhost:11434"

    # JWT
    JWT_SECRET_KEY: str = "your-super-secret-key-change-this-in-production-12345"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440

    # Social
    YOUTUBE_ENABLED: bool = False
    INSTAGRAM_USERNAME: Optional[str] = None
    INSTAGRAM_PASSWORD: Optional[str] = None
    FACEBOOK_PAGE_ACCESS_TOKEN: Optional[str] = None
    CHANNEL_NAME: str = "AI News"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8-sig",
        extra="ignore"
    )

    def get_all_feeds(self) -> List[str]:
        """Return combined list of all RSS feeds (main + regional)."""
        feeds = []
        if self.RSS_FEEDS:
            main = [f.strip() for f in self.RSS_FEEDS.split(",") if f.strip()]
            feeds.extend(main)
        
        # Add all regional feeds that are not None or empty
        regional = [
            self.GUJARAT_RSS_FEED,
            self.MAHARASHTRA_RSS_FEED,
            self.TAMILNADU_RSS_FEED,
            self.KERALA_RSS_FEED,
            self.KARNATAKA_RSS_FEED,
            self.TELANGANA_RSS_FEED,
            self.ANDHRAPRADESH_RSS_FEED,
            self.DELHI_RSS_FEED,
            self.WESTBENGAL_RSS_FEED,
            self.UTTARPRADESH_RSS_FEED,
        ]
        for feed in regional:
            if feed and feed.strip():
                feeds.append(feed.strip())
        
        # Remove duplicates (preserve order)
        return list(dict.fromkeys(feeds))

@lru_cache()
def get_settings() -> Settings:
    return Settings()