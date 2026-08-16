# app/scheduler.py
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from app.database import SessionLocal
from app.rss_ingest import fetch_and_store

logger = logging.getLogger(__name__)

# Create a global scheduler instance
scheduler = BackgroundScheduler()

def fetch_job():
    """
    Job function to be executed periodically.
    Fetches and stores news articles from all configured RSS feeds.
    """
    logger.info("Running scheduled ingestion...")
    db = SessionLocal()
    try:
        count = fetch_and_store(db)
        logger.info(f"Scheduled ingestion added {count} new articles.")
    except Exception as e:
        logger.error(f"Scheduled ingestion failed: {e}", exc_info=True)
    finally:
        db.close()

def start_scheduler(interval_seconds: int = 300):
    """
    Starts the background scheduler if it is not already running.

    Args:
        interval_seconds (int): Time between fetch jobs in seconds. Default 300 (5 minutes).
    """
    if not scheduler.running:
        scheduler.add_job(
            fetch_job,
            trigger=IntervalTrigger(seconds=interval_seconds),
            id="fetch_news",
            replace_existing=True,
        )
        scheduler.start()
        logger.info(f"Scheduler started. Fetching news every {interval_seconds} seconds.")
        # Run immediately once to populate data right away
        fetch_job()
    else:
        logger.info("Scheduler already running.")

def stop_scheduler():
    """Stops the scheduler if it is running."""
    if scheduler.running:
        scheduler.shutdown()
        logger.info("Scheduler stopped.")
    else:
        logger.info("Scheduler is not running.")