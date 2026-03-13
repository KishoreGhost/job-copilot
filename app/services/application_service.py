import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.adapters.registry import PlatformRegistry
from app.models import Application, JobPosting, PlatformCredential, ResumeVariant, User
from app.services.auth_service import decrypt

logger = logging.getLogger(__name__)


def approve_job(db: Session, job_id: int) -> JobPosting:
    """Mark a job as approved for application."""
    job = db.query(JobPosting).filter_by(id=job_id).first()
    if not job:
        raise ValueError(f"Job {job_id} not found")
    job.status = "approved"
    db.commit()
    db.refresh(job)
    return job


def reject_job(db: Session, job_id: int) -> JobPosting:
    """Mark a job as rejected."""
    job = db.query(JobPosting).filter_by(id=job_id).first()
    if not job:
        raise ValueError(f"Job {job_id} not found")
    job.status = "rejected"
    db.commit()
    db.refresh(job)
    return job


def apply_to_job(db: Session, job_id: int) -> Application:
    """
    Apply to an approved job:
    1. Get job details & user credentials
    2. Init platform adapter
    3. Submit application via Selenium
    4. Record result
    """
    job = db.query(JobPosting).filter_by(id=job_id).first()
    if not job:
        raise ValueError(f"Job {job_id} not found")
    if job.status not in ("approved", "pending_review"):
        raise ValueError(f"Job {job_id} is not approved (status: {job.status})")

    user = db.query(User).filter_by(id=job.user_id).first()
    cred = (
        db.query(PlatformCredential)
        .filter_by(user_id=job.user_id, platform=job.platform, is_active=True)
        .first()
    )
    if not cred:
        raise ValueError(f"No credentials for {job.platform}")

    # Get resume variant if one was tailored, else use original
    resume_variant = (
        db.query(ResumeVariant)
        .filter_by(user_id=job.user_id, job_id=job_id)
        .order_by(ResumeVariant.created_at.desc())
        .first()
    )

    resume_path = user.resume_path or ""

    # Create application record
    app = Application(
        user_id=job.user_id,
        job_id=job_id,
        resume_variant_id=resume_variant.id if resume_variant else None,
        status="pending",
    )
    db.add(app)
    db.commit()

    # Attempt to apply via adapter
    adapter = PlatformRegistry.get(job.platform)
    try:
        username = decrypt(cred.encrypted_username)
        password = decrypt(cred.encrypted_password)

        logged_in = False
        if cred.cookies_json:
            logged_in = adapter.load_cookies(cred.cookies_json)
        if not logged_in:
            logged_in = adapter.login(username, password)

        if not logged_in:
            app.status = "failed"
            app.error_message = "Login failed"
            db.commit()
            raise RuntimeError("Failed to login")

        # Save fresh cookies
        cookies = adapter.save_cookies()
        if cookies:
            cred.cookies_json = cookies
            db.commit()

        # Build ScrapedJob from DB record for the adapter
        from app.adapters.base import ScrapedJob
        scraped = ScrapedJob(
            external_job_id=job.external_job_id or "",
            platform=job.platform,
            title=job.title,
            company=job.company or "",
            job_url=job.job_url or "",
        )

        success = adapter.apply_to_job(scraped, resume_path)

        if success:
            app.status = "submitted"
            app.applied_at = datetime.now(timezone.utc)
            job.status = "applied"
        else:
            app.status = "failed"
            app.error_message = "Apply button not found or application not confirmed"

        db.commit()
        db.refresh(app)
        return app

    except Exception as e:
        app.status = "failed"
        app.error_message = str(e)
        db.commit()
        logger.error(f"Application failed for job {job_id}: {e}")
        raise
    finally:
        adapter.close()
