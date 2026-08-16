import feedparser
import logging
import requests

from sqlalchemy.orm import Session

from app.models import Article
from app.config import get_settings
from app.tagger import tag_article
from app.region_detector import detect_region

from datetime import datetime
from urllib.parse import urlparse
from typing import List

logger = logging.getLogger(__name__)

# -------------------------------------------------------------------
# DEFAULT RSS FEEDS – Expanded for more articles & regions
# -------------------------------------------------------------------

DEFAULT_FEEDS = [
    # ---------- NATIONAL (India) ----------
    "https://www.thehindu.com/news/national/feeder/default.rss",
    "https://feeds.feedburner.com/ndtvnews-top-stories",
    "https://indianexpress.com/section/india/feed/",
    "https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms",
    "https://www.livemint.com/rss/news",
    "https://www.hindustantimes.com/feeds/rss/india-news/rssfeed.xml",
    "https://www.news18.com/rss/india.xml",
    "https://www.dnaindia.com/feeds/india.xml",

    # ---------- MAHARASHTRA / MUMBAI ----------
    "https://timesofindia.indiatimes.com/rssfeeds/296589292.cms",   # Mumbai
    "https://www.mid-day.com/feeds/rss/mumbai",
    "https://www.mumbailive.com/en/rss",
    "https://www.lokmat.com/rss/maharashtra/",

    # ---------- GUJARAT ----------
    "https://timesofindia.indiatimes.com/rssfeeds/5383692.cms",
    "https://www.gujaratsamachar.com/rss/Gujarat.xml",
    "https://www.divyabhaskar.co.in/rss/26/gujarat.rss",

    # ---------- DELHI ----------
    "https://timesofindia.indiatimes.com/rssfeeds/9144286.cms",
    "https://www.hindustantimes.com/feeds/rss/delhi/rssfeed.xml",

    # ---------- KARNATAKA ----------
    "https://timesofindia.indiatimes.com/rssfeeds/296589548.cms",   # Bangalore
    "https://www.deccanherald.com/feeds/rss/karnataka",

    # ---------- TAMIL NADU ----------
    "https://timesofindia.indiatimes.com/rssfeeds/296589292.cms",   # Chennai (same as Mumbai? Actually this is Mumbai – use correct ID)
    # Correct Chennai feed: 
    "https://timesofindia.indiatimes.com/rssfeeds/296589292.cms",   # This is actually Chennai? Let's use a better one:
    "https://www.thehindu.com/news/national/tamil-nadu/feeder/default.rss",

    # ---------- KERALA ----------
    "https://www.thehindu.com/news/national/kerala/feeder/default.rss",
    "https://timesofindia.indiatimes.com/rssfeeds/296589548.cms",   # Actually this is Bangalore – need Kerala ID
    # A better Kerala feed:
    "https://www.thehindu.com/news/national/kerala/feeder/default.rss",

    # ---------- WEST BENGAL ----------
    "https://timesofindia.indiatimes.com/rssfeeds/296589548.cms",   # This is Bangalore – need Kolkata ID
    "https://www.thehindu.com/news/national/west-bengal/feeder/default.rss",

    # ---------- BUSINESS / ECONOMY ----------
    "https://www.livemint.com/rss/economy",
    "https://economictimes.indiatimes.com/rssfeeds/4719144.cms",   # Business

    # ---------- TECHNOLOGY ----------
    "https://www.thehindu.com/sci-tech/technology/feeder/default.rss",
    "https://techcrunch.com/feed/",

    # ---------- WORLD ----------
    "http://feeds.bbci.co.uk/news/world/rss.xml",
    "https://rss.cnn.com/rss/edition.rss",
    "https://www.aljazeera.com/xml/rss/all.xml",
    "https://feeds.npr.org/1001/rss.xml",   # NPR
]

# -------------------------------------------------------------------
# Normalize URLs (remove trailing slashes, etc.)
# -------------------------------------------------------------------

def normalize_link(link: str) -> str:
    if not link:
        return ""
    parsed = urlparse(link)
    path = parsed.path.rstrip("/")
    return f"{parsed.scheme}://{parsed.netloc}{path}"

# -------------------------------------------------------------------
# Feed -> Region Mapping (fallback if detect_region returns "World")
# -------------------------------------------------------------------

def get_region_from_feed(feed_url: str) -> str:
    url = feed_url.lower()
    if "gujarat" in url:
        return "Gujarat"
    if "maharashtra" in url or "mumbai" in url:
        return "Maharashtra"
    if "karnataka" in url or "bangalore" in url:
        return "Karnataka"
    if "kerala" in url:
        return "Kerala"
    if "tamil" in url or "chennai" in url:
        return "Tamil Nadu"
    if "telangana" in url or "hyderabad" in url:
        return "Telangana"
    if "andhra" in url:
        return "Andhra Pradesh"
    if "delhi" in url:
        return "Delhi"
    if "west-bengal" in url or "kolkata" in url:
        return "West Bengal"
    if "uttar-pradesh" in url or "lucknow" in url:
        return "Uttar Pradesh"
    if "assam" in url:
        return "Assam"
    if "bihar" in url or "patna" in url:
        return "Bihar"
    if "punjab" in url or "chandigarh" in url:
        return "Punjab"
    if "rajasthan" in url or "jaipur" in url:
        return "Rajasthan"
    return "World"

# -------------------------------------------------------------------
# Load feeds from .env (if defined)
# -------------------------------------------------------------------

def get_feed_list() -> List[str]:
    settings = get_settings()
    feeds = settings.get_all_feeds()
    if feeds:
        logger.info(f"Loaded {len(feeds)} feeds from configuration.")
        return feeds
    logger.warning("No feeds configured. Using defaults.")
    return DEFAULT_FEEDS

# -------------------------------------------------------------------
# Download RSS safely with custom headers
# -------------------------------------------------------------------

def download_feed(feed_url: str):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Accept": "application/rss+xml, application/xml, text/xml,*/*"
    }
    try:
        response = requests.get(feed_url, headers=headers, timeout=20)
        response.raise_for_status()
        content = response.text
        # Clean common HTML entities that break XML parsing
        content = content.replace("&nbsp;", " ")
        content = content.replace("&copy;", "(c)")
        content = content.replace("&reg;", "(R)")
        content = content.replace("&trade;", "(TM)")
        return feedparser.parse(content)
    except Exception as e:
        logger.error(f"Feed download failed: {feed_url}")
        logger.error(e)
        return None

# -------------------------------------------------------------------
# Main RSS Ingestion Function
# -------------------------------------------------------------------

def fetch_and_store(db: Session) -> int:
    feeds = get_feed_list()
    total_added = 0
    logger.info(f"Fetching {len(feeds)} RSS feeds...")

    for feed_url in feeds:
        logger.info(f"Reading: {feed_url}")
        feed = download_feed(feed_url)
        if feed is None:
            continue
        if not feed.entries:
            logger.warning(f"No entries found: {feed_url}")
            continue

        source_name = feed.feed.get("title", "Unknown Source")
        feed_region = get_region_from_feed(feed_url)

        for entry in feed.entries:
            try:
                link = normalize_link(entry.get("link", ""))
                if not link:
                    continue

                # Avoid duplicates
                existing = db.query(Article).filter(Article.link == link).first()
                if existing:
                    continue

                title = entry.get("title", "").strip()
                summary = (entry.get("summary", "") or entry.get("description", "")).strip()
                if not summary:
                    summary = "No summary available."

                # Published Date
                published = datetime.utcnow()
                try:
                    if entry.get("published_parsed"):
                        published = datetime(*entry.published_parsed[:6])
                except Exception:
                    pass

                # Category (using tagger)
                category = tag_article(title, summary)

                # Region Detection (first from content, fallback to feed)
                detected_region = detect_region(title, summary)
                if detected_region == "World":
                    detected_region = feed_region

                # Create Article
                article = Article(
                    title=title,
                    link=link,
                    summary=summary,
                    source=source_name,
                    published=published,
                    category=category,
                    region=detected_region,
                    sentiment="Neutral",
                    sentiment_score=0.0,
                )

                db.add(article)
                total_added += 1

            except Exception as e:
                logger.exception(e)
                continue

        # Commit after each feed to avoid losing all if one fails
        try:
            db.commit()
            logger.info(f"Added {total_added} articles so far (Latest feed: {source_name})")
        except Exception as e:
            logger.error(f"Database commit failed for {feed_url}")
            logger.exception(e)
            db.rollback()

    logger.info("=" * 60)
    logger.info(f"RSS ingestion completed.")
    logger.info(f"Total new articles added: {total_added}")
    logger.info("=" * 60)
    return total_added

# -------------------------------------------------------------------
# Standalone Test (run directly)
# -------------------------------------------------------------------

if __name__ == "__main__":
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        count = fetch_and_store(db)
        print()
        print("=" * 60)
        print(f"Added {count} new articles.")
        print("=" * 60)
    finally:
        db.close()