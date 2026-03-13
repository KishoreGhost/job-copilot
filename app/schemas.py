from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# ── User / Onboarding ──────────────────────────────────────────────

class OnboardRequest(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    job_keywords: List[str] = []
    job_locations: List[str] = []
    experience_years: int = 0
    min_salary: Optional[int] = None
    notification_email: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    is_onboarded: bool
    resume_path: Optional[str] = None
    job_keywords: List[str] = []
    job_locations: List[str] = []
    experience_years: int = 0

    model_config = {"from_attributes": True}


# ── Platform Credentials ───────────────────────────────────────────

class PlatformConnectRequest(BaseModel):
    username: str
    password: str


class PlatformCredentialResponse(BaseModel):
    id: int
    platform: str
    is_active: bool
    last_verified: Optional[datetime] = None

    model_config = {"from_attributes": True}


# ── Jobs ───────────────────────────────────────────────────────────

class JobResponse(BaseModel):
    id: int
    platform: str
    title: str
    company: Optional[str] = None
    location: Optional[str] = None
    salary: Optional[str] = None
    experience_required: Optional[str] = None
    job_url: Optional[str] = None
    job_type: Optional[str] = None
    match_score: float = 0.0
    status: str
    scraped_at: datetime

    model_config = {"from_attributes": True}


class JobDetailResponse(JobResponse):
    description: Optional[str] = None
    posted_date: Optional[str] = None


class JobActionRequest(BaseModel):
    action: str  # "approve" or "reject"


# ── Applications ───────────────────────────────────────────────────

class ApplicationResponse(BaseModel):
    id: int
    job_id: int
    status: str
    applied_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime
    job: Optional[JobResponse] = None

    model_config = {"from_attributes": True}


# ── Resume Tailoring ──────────────────────────────────────────────

class TailorResumeRequest(BaseModel):
    job_id: int


class TailorResumeResponse(BaseModel):
    original_text: str
    tailored_text: str
    variant_id: int


# ── Scraping ───────────────────────────────────────────────────────

class ScrapeRequest(BaseModel):
    platform: str = "naukri"


class ScrapeResponse(BaseModel):
    jobs_found: int
    new_jobs: int
    status: str


# ── Schedule ───────────────────────────────────────────────────────

class ScheduleResponse(BaseModel):
    is_running: bool
    interval_minutes: int
    next_run: Optional[str] = None


# ── Naukri Setup ──────────────────────────────────────────────────

class NaukriSetupResponse(BaseModel):
    status: str  # "completed" or "partial" or "failed"
    sections: dict  # section_name -> "success" or error message
    message: str
