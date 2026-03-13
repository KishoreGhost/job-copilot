import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from app.config import settings
from app.db import SessionLocal

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()
_is_running = False


def _scrape_all_platforms():
    """Scheduled task: scrape all active platforms for all users."""
    from app.models import User, PlatformCredential
    from app.services.scraper_service import run_scrape
    from app.services.email_service import send_new_jobs_email

    db = SessionLocal()
    try:
        users = db.query(User).filter_by(is_onboarded=True).all()
        for user in users:
            creds = (
                db.query(PlatformCredential)
                .filter_by(user_id=user.id, is_active=True)
                .all()
            )
            for cred in creds:
                try:
                    result = run_scrape(db, user.id, cred.platform)
                    if result["new_jobs"] > 0:
                        send_new_jobs_email(db, user)
                except Exception as e:
                    logger.error(
                        f"Scheduled scrape failed for user={user.id} "
                        f"platform={cred.platform}: {e}"
                    )
    finally:
        db.close()


def start_scheduler():
    """Start the background scheduler."""
    global _is_running
    if _is_running:
        logger.info("Scheduler already running.")
        return

    scheduler.add_job(
        _scrape_all_platforms,
        trigger=IntervalTrigger(minutes=settings.SCRAPE_INTERVAL_MINUTES),
        id="scrape_all",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.start()
    _is_running = True
    logger.info(
        f"Scheduler started. Scraping every {settings.SCRAPE_INTERVAL_MINUTES} minutes."
    )


def stop_scheduler():
    """Stop the background scheduler."""
    global _is_running
    if not _is_running:
        return
    scheduler.remove_all_jobs()
    scheduler.shutdown(wait=False)
    _is_running = False
    logger.info("Scheduler stopped.")


def get_scheduler_status() -> dict:
    """Get current scheduler state."""
    next_run = None
    if _is_running:
        jobs = scheduler.get_jobs()
        if jobs:
            next_run = str(jobs[0].next_run_time)
    return {
        "is_running": _is_running,
        "interval_minutes": settings.SCRAPE_INTERVAL_MINUTES,
        "next_run": next_run,
    }
