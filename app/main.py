import os
import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db, init_db
from app.models import (
    Application, JobPosting, PlatformCredential, ResumeVariant, User,
)
from app.schemas import (
    ApplicationResponse, JobActionRequest, JobDetailResponse, JobResponse,
    NaukriSetupResponse, OnboardRequest, PlatformConnectRequest,
    PlatformCredentialResponse, ScrapeRequest, ScrapeResponse,
    ScheduleResponse, TailorResumeRequest, TailorResumeResponse, UserResponse,
)
from app.services import auth_service
from app.services.scheduler_service import start_scheduler, stop_scheduler, get_scheduler_status

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info("Database initialized.")
    yield
    stop_scheduler()


app = FastAPI(title="Job Copilot", version="1.0.0", lifespan=lifespan)


# ── Helpers ────────────────────────────────────────────────────────

def _get_user(db: Session) -> User:
    """Get the single user (local-first, single-user app)."""
    user = db.query(User).first()
    if not user:
        raise HTTPException(404, "No user found. Complete onboarding first.")
    return user


# ── Onboarding ─────────────────────────────────────────────────────

@app.post("/onboard", response_model=UserResponse)
def onboard(req: OnboardRequest, db: Session = Depends(get_db)):
    """Create or update the user profile."""
    user = db.query(User).first()
    if user:
        # Update existing
        for field, value in req.model_dump(exclude_unset=True).items():
            setattr(user, field, value)
    else:
        user = User(**req.model_dump())
        db.add(user)

    user.is_onboarded = True
    db.commit()
    db.refresh(user)
    return user


@app.get("/user", response_model=UserResponse)
def get_user(db: Session = Depends(get_db)):
    return _get_user(db)


@app.post("/resume/upload")
def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload a PDF resume."""
    user = _get_user(db)

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported.")

    # Save file
    filename = f"resume_{user.id}.pdf"
    filepath = os.path.join(DATA_DIR, filename)
    with open(filepath, "wb") as f:
        f.write(file.file.read())

    # Extract text
    resume_text = ""
    try:
        from PyPDF2 import PdfReader
        reader = PdfReader(filepath)
        resume_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as e:
        logger.warning(f"PDF text extraction failed: {e}")

    user.resume_path = filepath
    user.resume_text = resume_text
    db.commit()

    return {"message": "Resume uploaded", "path": filepath, "text_length": len(resume_text)}


# ── Platform Credentials ──────────────────────────────────────────

@app.post("/platforms/{platform}/connect", response_model=PlatformCredentialResponse)
def connect_platform(
    platform: str, req: PlatformConnectRequest, db: Session = Depends(get_db)
):
    """Save encrypted credentials for a job platform."""
    user = _get_user(db)

    # Upsert
    cred = (
        db.query(PlatformCredential)
        .filter_by(user_id=user.id, platform=platform.lower())
        .first()
    )
    if cred:
        cred.encrypted_username = auth_service.encrypt(req.username)
        cred.encrypted_password = auth_service.encrypt(req.password)
        cred.is_active = True
    else:
        cred = PlatformCredential(
            user_id=user.id,
            platform=platform.lower(),
            encrypted_username=auth_service.encrypt(req.username),
            encrypted_password=auth_service.encrypt(req.password),
        )
        db.add(cred)

    db.commit()
    db.refresh(cred)
    return cred


@app.get("/platforms", response_model=list[PlatformCredentialResponse])
def list_platforms(db: Session = Depends(get_db)):
    user = _get_user(db)
    return db.query(PlatformCredential).filter_by(user_id=user.id).all()


# ── Scraping ───────────────────────────────────────────────────────

@app.post("/scrape", response_model=ScrapeResponse)
def trigger_scrape(req: ScrapeRequest, db: Session = Depends(get_db)):
    """Manually trigger a scrape for a platform."""
    from app.services.scraper_service import run_scrape

    user = _get_user(db)
    try:
        result = run_scrape(db, user.id, req.platform)
        return result
    except Exception as e:
        raise HTTPException(500, str(e))


# ── Jobs ───────────────────────────────────────────────────────────

@app.get("/jobs", response_model=list[JobResponse])
def list_jobs(
    status: Optional[str] = None,
    platform: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List scraped jobs, optionally filtered."""
    user = _get_user(db)
    query = db.query(JobPosting).filter_by(user_id=user.id)

    if status:
        query = query.filter_by(status=status)
    if platform:
        query = query.filter_by(platform=platform.lower())

    return query.order_by(JobPosting.scraped_at.desc()).all()


@app.get("/jobs/{job_id}", response_model=JobDetailResponse)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(JobPosting).filter_by(id=job_id).first()
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@app.post("/jobs/{job_id}/approve", response_model=JobResponse)
def approve_job_route(job_id: int, db: Session = Depends(get_db)):
    from app.services.application_service import approve_job
    return approve_job(db, job_id)


@app.post("/jobs/{job_id}/reject", response_model=JobResponse)
def reject_job_route(job_id: int, db: Session = Depends(get_db)):
    from app.services.application_service import reject_job
    return reject_job(db, job_id)


@app.post("/jobs/{job_id}/apply", response_model=ApplicationResponse)
def apply_job_route(job_id: int, db: Session = Depends(get_db)):
    """Approve (if needed) and apply to a job."""
    from app.services.application_service import apply_to_job

    job = db.query(JobPosting).filter_by(id=job_id).first()
    if not job:
        raise HTTPException(404, "Job not found")
    if job.status == "pending_review":
        job.status = "approved"
        db.commit()
    try:
        return apply_to_job(db, job_id)
    except Exception as e:
        raise HTTPException(500, str(e))


# ── Applications ───────────────────────────────────────────────────

@app.get("/applications", response_model=list[ApplicationResponse])
def list_applications(db: Session = Depends(get_db)):
    user = _get_user(db)
    return (
        db.query(Application)
        .filter_by(user_id=user.id)
        .order_by(Application.created_at.desc())
        .all()
    )


# ── Resume Tailoring ──────────────────────────────────────────────

@app.post("/resume/tailor", response_model=TailorResumeResponse)
def tailor_resume_route(req: TailorResumeRequest, db: Session = Depends(get_db)):
    from app.services.resume_tailor_service import tailor_resume

    user = _get_user(db)
    if not user.resume_text:
        raise HTTPException(400, "Upload a resume first.")

    job = db.query(JobPosting).filter_by(id=req.job_id).first()
    if not job:
        raise HTTPException(404, "Job not found")

    tailored = tailor_resume(user.resume_text, job.description or job.title)

    variant = ResumeVariant(
        user_id=user.id,
        job_id=job.id,
        original_text=user.resume_text,
        tailored_text=tailored,
    )
    db.add(variant)
    db.commit()
    db.refresh(variant)

    return TailorResumeResponse(
        original_text=user.resume_text,
        tailored_text=tailored,
        variant_id=variant.id,
    )


# ── Ollama Status ─────────────────────────────────────────────────

@app.get("/ollama/status")
def ollama_status():
    from app.services.resume_tailor_service import check_ollama_status
    return check_ollama_status()


# ── Scheduler ─────────────────────────────────────────────────────

@app.post("/schedule/start", response_model=ScheduleResponse)
def start_schedule():
    start_scheduler()
    return get_scheduler_status()


@app.post("/schedule/stop", response_model=ScheduleResponse)
def stop_schedule():
    stop_scheduler()
    return get_scheduler_status()


@app.get("/schedule/status", response_model=ScheduleResponse)
def schedule_status():
    return get_scheduler_status()


# ── Naukri Profile Setup ─────────────────────────────────────────

@app.post("/platforms/naukri/setup-profile", response_model=NaukriSetupResponse)
def setup_naukri_profile(db: Session = Depends(get_db)):
    """Auto-fill Naukri profile from the user's uploaded resume."""
    from app.adapters.registry import PlatformRegistry
    from app.services.resume_parser_service import parse_resume, generate_headline
    import dataclasses

    user = _get_user(db)
    if not user.resume_text:
        raise HTTPException(400, "Upload a resume first.")
    if not user.resume_path:
        raise HTTPException(400, "Resume file not found.")

    # Get Naukri credentials
    cred = (
        db.query(PlatformCredential)
        .filter_by(user_id=user.id, platform="naukri")
        .first()
    )
    if not cred:
        raise HTTPException(400, "Connect Naukri credentials first.")

    # Parse resume
    parsed = parse_resume(user.resume_text)

    # Convert dataclass to dict for the adapter
    parsed_dict = {
        "name": parsed.name or user.name,
        "email": parsed.email or user.email,
        "phone": parsed.phone or (user.phone or ""),
        "summary": parsed.summary,
        "skills": parsed.skills,
        "experience": [dataclasses.asdict(e) for e in parsed.experience],
        "education": [dataclasses.asdict(e) for e in parsed.education],
        "current_title": parsed.current_title,
        "current_company": parsed.current_company,
        "total_years": parsed.total_years or user.experience_years,
        "headline": generate_headline(
            parsed.current_title, parsed.total_years or user.experience_years
        ),
    }

    # Run setup
    adapter = PlatformRegistry.get("naukri")
    username = auth_service.decrypt(cred.encrypted_username)
    password = auth_service.decrypt(cred.encrypted_password)

    try:
        adapter.login(username, password)
        sections = adapter.setup_profile(user.resume_path, parsed_dict)

        # Save cookies after setup
        cookies = adapter.save_cookies()
        if cookies:
            cred.session_cookies = cookies
            db.commit()

        succeeded = sum(1 for v in sections.values() if v == "success")
        total = len(sections)

        if succeeded == total:
            status = "completed"
            message = "All profile sections filled successfully."
        elif succeeded > 0:
            status = "partial"
            message = f"{succeeded}/{total} sections completed."
        else:
            status = "failed"
            message = "Could not fill any profile sections."

        return NaukriSetupResponse(status=status, sections=sections, message=message)

    except Exception as e:
        logger.error(f"Naukri setup failed: {e}")
        raise HTTPException(500, f"Setup failed: {str(e)}")
    finally:
        adapter.close()
