import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from sqlalchemy.orm import Session

from app.config import settings
from app.models import JobPosting, User

logger = logging.getLogger(__name__)


def send_email(to_email: str, subject: str, html_body: str) -> bool:
    """Send an HTML email via Gmail SMTP."""
    if not settings.GMAIL_ADDRESS or not settings.GMAIL_APP_PASSWORD:
        logger.warning("Gmail not configured. Skipping email.")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.GMAIL_ADDRESS
    msg["To"] = to_email
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(settings.GMAIL_ADDRESS, settings.GMAIL_APP_PASSWORD)
            server.sendmail(settings.GMAIL_ADDRESS, to_email, msg.as_string())
        logger.info(f"Email sent to {to_email}: {subject}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False


def send_new_jobs_email(db: Session, user: User):
    """Send digest of new pending jobs to user."""
    to_email = user.notification_email or user.email
    if not to_email:
        return

    new_jobs = (
        db.query(JobPosting)
        .filter_by(user_id=user.id, status="pending_review")
        .order_by(JobPosting.scraped_at.desc())
        .limit(50)
        .all()
    )

    if not new_jobs:
        return

    rows = ""
    for job in new_jobs:
        rows += f"""
        <tr>
            <td style="padding:8px;border:1px solid #ddd;">
                <a href="{job.job_url or '#'}">{job.title}</a>
            </td>
            <td style="padding:8px;border:1px solid #ddd;">{job.company or '-'}</td>
            <td style="padding:8px;border:1px solid #ddd;">{job.location or '-'}</td>
            <td style="padding:8px;border:1px solid #ddd;">{job.salary or '-'}</td>
            <td style="padding:8px;border:1px solid #ddd;">{job.platform}</td>
        </tr>"""

    html = f"""
    <html>
    <body style="font-family:Arial,sans-serif;max-width:800px;margin:auto;">
        <h2>Hi {user.name},</h2>
        <p>Job Copilot found <strong>{len(new_jobs)}</strong> new job matches!</p>
        <table style="border-collapse:collapse;width:100%;">
            <tr style="background:#2563eb;color:white;">
                <th style="padding:10px;">Title</th>
                <th style="padding:10px;">Company</th>
                <th style="padding:10px;">Location</th>
                <th style="padding:10px;">Salary</th>
                <th style="padding:10px;">Platform</th>
            </tr>
            {rows}
        </table>
        <p style="margin-top:20px;">
            <a href="http://localhost:8501" style="background:#2563eb;color:white;
               padding:10px 20px;text-decoration:none;border-radius:5px;">
                Review & Approve in Dashboard
            </a>
        </p>
        <p style="color:#888;font-size:12px;">— Job Copilot Bot</p>
    </body>
    </html>"""

    send_email(
        to_email=to_email,
        subject=f"Job Copilot: {len(new_jobs)} New Jobs Found!",
        html_body=html,
    )
