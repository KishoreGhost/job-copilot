"""
Reusable UI components for the premium dark theme.
"""
import streamlit as st
from ui.styles import COLORS


def page_header(title: str, subtitle: str = ""):
    """Render a gradient page header."""
    sub_html = f'<div class="subtitle">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f'<div class="page-header"><h1>{title}</h1>{sub_html}</div>',
        unsafe_allow_html=True,
    )


def metric_card(label: str, value, accent: str = "cyan"):
    """Render a styled metric card. accent: cyan|amber|green|red."""
    st.markdown(
        f"""<div class="metric-card {accent}">
            <div class="metric-value">{value}</div>
            <div class="metric-label">{label}</div>
        </div>""",
        unsafe_allow_html=True,
    )


def status_badge(status: str) -> str:
    """Return HTML for a status badge. Use with unsafe_allow_html=True."""
    badge_class = {
        "pending_review": "badge-pending",
        "pending": "badge-pending",
        "approved": "badge-approved",
        "rejected": "badge-rejected",
        "applied": "badge-applied",
        "submitted": "badge-applied",
        "failed": "badge-failed",
    }.get(status, "badge-pending")
    display = status.replace("_", " ").title()
    return f'<span class="status-badge {badge_class}">{display}</span>'


def job_card_html(job: dict) -> str:
    """Return HTML for a styled job card."""
    company = job.get("company") or ""
    meta_parts = []
    if job.get("location"):
        meta_parts.append(job["location"])
    if job.get("salary"):
        meta_parts.append(job["salary"])
    if job.get("experience_required"):
        meta_parts.append(job["experience_required"])
    meta_str = " &bull; ".join(meta_parts)

    badge = status_badge(job.get("status", "pending_review"))

    return f"""<div class="job-card">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;">
            <div>
                <div class="job-title">{job.get('title', '')}</div>
                <div class="job-company">{company}</div>
                <div class="job-meta">{meta_str}</div>
            </div>
            <div>{badge}</div>
        </div>
    </div>"""


def empty_state(icon: str, title: str, message: str):
    """Render a centered empty state."""
    st.markdown(
        f"""<div class="empty-state">
            <div class="empty-icon">{icon}</div>
            <div class="empty-title">{title}</div>
            <div>{message}</div>
        </div>""",
        unsafe_allow_html=True,
    )


def step_indicator(steps: list[str], current: int):
    """Render a horizontal step indicator. current is 0-indexed."""
    items = ""
    for i, label in enumerate(steps):
        cls = "done" if i < current else ("active" if i == current else "")
        items += f'<div class="step {cls}">{label}</div>'
    st.markdown(
        f'<div class="step-indicator">{items}</div>',
        unsafe_allow_html=True,
    )


def section_card(title: str):
    """Render opening HTML for a dark section card. Close with section_card_end()."""
    st.markdown(
        f'<div class="setup-section"><h3>{title}</h3>',
        unsafe_allow_html=True,
    )


def section_card_end():
    """Close a section card."""
    st.markdown("</div>", unsafe_allow_html=True)
