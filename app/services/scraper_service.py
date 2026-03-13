import logging
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session

from app.adapters.base import ScrapedJob
from app.adapters.registry import PlatformRegistry
from app.models import (
    JobPosting, PlatformCredential, ScrapingLog, User,
)
from app.services.auth_service import decrypt

logger = logging.getLogger(__name__)


def run_scrape(db: Session, user_id: int, platform: str = "naukri") -> dict:
    """
    Full scraping cycle for a user + platform:
    1. Load credentials
    2. Init adapter & login
    3. Search jobs
    4. Deduplicate & save new ones
    5. Log results
    """
    log = ScrapingLog(user_id=user_id, platform=platform)
    db.add(log)
    db.commit()

    try:
        # Get user preferences
        user = db.query(User).filter_by(id=user_id).first()
        if not user:
            raise ValueError(f"User {user_id} not found")

        # Get credentials
        cred = (
            db.query(PlatformCredential)
            .filter_by(user_id=user_id, platform=platform, is_active=True)
            .first()
        )
        if not cred:
            raise ValueError(f"No active credentials for {platform}")

        username = decrypt(cred.encrypted_username)
        password = decrypt(cred.encrypted_password)

        # Init adapter
        adapter = PlatformRegistry.get(platform)

        # Try cookies first, fallback to login
        logged_in = False
        if cred.cookies_json:
            logged_in = adapter.load_cookies(cred.cookies_json)

        if not logged_in:
            logged_in = adapter.login(username, password)
            if not logged_in:
                raise RuntimeError(f"Failed to login to {platform}")

            # Save cookies for next time
            cookies = adapter.save_cookies()
            if cookies:
                cred.cookies_json = cookies
                db.commit()

        # Search
        scraped_jobs = adapter.search_jobs(
            keywords=user.job_keywords or [],
            locations=user.job_locations or [],
            experience_years=user.experience_years or 0,
            pages=3,
        )

        adapter.close()

        # Deduplicate and save
        new_jobs = _save_new_jobs(db, user_id, scraped_jobs)

        # Update log
        log.completed_at = datetime.now(timezone.utc)
        log.jobs_found = len(scraped_jobs)
        log.new_jobs = len(new_jobs)
        log.status = "success"
        db.commit()

        logger.info(
            f"Scrape complete: {len(scraped_jobs)} found, {len(new_jobs)} new"
        )
        return {
            "jobs_found": len(scraped_jobs),
            "new_jobs": len(new_jobs),
            "status": "success",
        }

    except Exception as e:
        log.completed_at = datetime.now(timezone.utc)
        log.status = "failed"
        log.error_message = str(e)
        db.commit()
        logger.error(f"Scrape failed: {e}")
        raise


def _save_new_jobs(
    db: Session, user_id: int, jobs: List[ScrapedJob]
) -> List[JobPosting]:
    """Save jobs that don't already exist in DB."""
    new_entries = []

    for job in jobs:
        exists = (
            db.query(JobPosting)
            .filter_by(
                user_id=user_id,
                platform=job.platform,
                external_job_id=job.external_job_id,
            )
            .first()
        )
        if exists:
            continue

        posting = JobPosting(
            user_id=user_id,
            external_job_id=job.external_job_id,
            platform=job.platform,
            title=job.title,
            company=job.company,
            description=job.description,
            location=job.location,
            salary=job.salary,
            experience_required=job.experience_required,
            job_url=job.job_url,
            job_type=job.job_type,
            posted_date=job.posted_date,
            status="pending_review",
        )
        db.add(posting)
        new_entries.append(posting)

    db.commit()
    return new_entries
