import logging
import threading

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.exc import SQLAlchemyError

from sana.config import settings

logger = logging.getLogger(__name__)

# Lock to prevent overlapping data ingestion + analysis runs
_ingestion_lock = threading.Lock()


def run_data_ingestion():
    """Background task: fetch latest data for all active tickers, then run analysis."""
    if not _ingestion_lock.acquire(blocking=False):
        logger.warning("Data ingestion already running, skipping this cycle")
        return

    try:
        _run_data_ingestion_locked()
    finally:
        _ingestion_lock.release()


def _run_data_ingestion_locked():
    """Actual ingestion logic, called while holding the lock."""
    from sana.core.data_manager import DataManager
    from sana.database import SessionLocal
    from sana.tasks.analysis_pipeline import run_analysis_pipeline

    db = SessionLocal()
    try:
        manager = DataManager(db)
        results = manager.refresh_all_tickers()
        logger.info(f"Data ingestion complete: {results}")
    except SQLAlchemyError:
        logger.exception("Data ingestion failed: database error")
        db.rollback()
    except (ConnectionError, TimeoutError, OSError):
        logger.exception("Data ingestion failed: network error")
    except Exception:
        logger.exception("Data ingestion failed: unexpected error")
    finally:
        db.close()

    # Chain: run analysis after data ingestion
    try:
        run_analysis_pipeline()
    except Exception:
        logger.exception("Analysis pipeline failed after data ingestion")


def start_scheduler() -> BackgroundScheduler:
    """Start the background task scheduler."""
    scheduler = BackgroundScheduler()

    scheduler.add_job(
        run_data_ingestion,
        trigger=IntervalTrigger(minutes=settings.data_ingestion_interval_minutes),
        id="data_ingestion",
        name="Market Data Ingestion + Analysis",
        replace_existing=True,
        max_instances=1,  # APScheduler-level guard (in addition to our lock)
    )

    scheduler.start()
    logger.info(
        f"Scheduler started — data ingestion every {settings.data_ingestion_interval_minutes} min"
    )
    return scheduler
