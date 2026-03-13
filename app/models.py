from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean, Float, ForeignKey, JSON,
)
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.db import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    phone = Column(String, nullable=True)
    resume_path = Column(String, nullable=True)  # path to uploaded PDF
    resume_text = Column(Text, nullable=True)     # extracted text from PDF
    job_keywords = Column(JSON, default=list)     # ["python", "fastapi"]
    job_locations = Column(JSON, default=list)    # ["bangalore", "remote"]
    experience_years = Column(Integer, default=0)
    min_salary = Column(Integer, nullable=True)   # in LPA
    notification_email = Column(String, nullable=True)
    is_onboarded = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    credentials = relationship("PlatformCredential", back_populates="user")
    jobs = relationship("JobPosting", back_populates="user")
    applications = relationship("Application", back_populates="user")


class PlatformCredential(Base):
    __tablename__ = "platform_credentials"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    platform = Column(String, nullable=False)  # "naukri", "linkedin", etc.
    encrypted_username = Column(String, nullable=False)
    encrypted_password = Column(String, nullable=False)
    cookies_json = Column(Text, nullable=True)  # saved session cookies
    is_active = Column(Boolean, default=True)
    last_verified = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="credentials")


class JobPosting(Base):
    __tablename__ = "job_postings"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    external_job_id = Column(String, nullable=True)  # platform-specific ID
    platform = Column(String, nullable=False)
    title = Column(String, nullable=False)
    company = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    location = Column(String, nullable=True)
    salary = Column(String, nullable=True)
    experience_required = Column(String, nullable=True)
    job_url = Column(String, nullable=True)
    job_type = Column(String, nullable=True)  # "direct_apply" or "external"
    posted_date = Column(String, nullable=True)
    match_score = Column(Float, default=0.0)
    status = Column(String, default="pending_review")  # pending_review, approved, rejected, applied, skipped
    scraped_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="jobs")
    applications = relationship("Application", back_populates="job")


class ResumeVariant(Base):
    __tablename__ = "resume_variants"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("job_postings.id"), nullable=True)
    original_text = Column(Text, nullable=False)
    tailored_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("job_postings.id"), nullable=False)
    resume_variant_id = Column(Integer, ForeignKey("resume_variants.id"), nullable=True)
    status = Column(String, default="pending")  # pending, submitted, failed
    applied_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="applications")
    job = relationship("JobPosting", back_populates="applications")
    resume = relationship("ResumeVariant")


class ScrapingLog(Base):
    __tablename__ = "scraping_logs"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    platform = Column(String, nullable=False)
    started_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)
    jobs_found = Column(Integer, default=0)
    new_jobs = Column(Integer, default=0)
    status = Column(String, default="running")  # running, success, failed
    error_message = Column(Text, nullable=True)
