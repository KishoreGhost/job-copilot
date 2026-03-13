import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

import streamlit as st
import requests

st.set_page_config(page_title="Applications | Job Copilot", layout="wide")

from ui.styles import inject_global_css
from ui.components import page_header, metric_card, status_badge, empty_state

st.markdown(inject_global_css(), unsafe_allow_html=True)

API_BASE = "http://localhost:8000"

page_header("Applications", "Track your job application history")

try:
    resp = requests.get(f"{API_BASE}/applications", timeout=10)
    if resp.status_code != 200:
        st.error("Failed to fetch applications.")
        st.stop()
    applications = resp.json()
except requests.ConnectionError:
    st.error("Backend not running.")
    st.stop()

if not applications:
    empty_state(
        "~",
        "No applications yet",
        "Approve and apply to jobs from the Dashboard.",
    )
    st.stop()

# ── Summary Metrics ───────────────────────────────────────────────

submitted = sum(1 for a in applications if a["status"] == "submitted")
failed = sum(1 for a in applications if a["status"] == "failed")
pending = sum(1 for a in applications if a["status"] == "pending")

c1, c2, c3, c4 = st.columns(4)
with c1:
    metric_card("Total", len(applications), "cyan")
with c2:
    metric_card("Submitted", submitted, "green")
with c3:
    metric_card("Failed", failed, "red")
with c4:
    metric_card("Pending", pending, "amber")

st.markdown("<br>", unsafe_allow_html=True)

# ── Application Cards ────────────────────────────────────────────

for app in applications:
    job = app.get("job")
    title = job.get("title", "Unknown Job") if job else f"Job #{app['job_id']}"
    company = job.get("company", "") if job else ""

    st.markdown(
        f'<div class="job-card">'
        f'<div style="display:flex;justify-content:space-between;align-items:flex-start;">'
        f'<div>'
        f'<div class="job-title">{title}</div>'
        f'<div class="job-company">{company}</div>'
        f'</div>'
        f'<div>{status_badge(app["status"])}</div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns([4, 2])
    with col1:
        meta_parts = []
        if job and job.get("platform"):
            meta_parts.append(job["platform"].title())
        if app.get("applied_at"):
            meta_parts.append(f"Applied: {app['applied_at'][:16]}")
        if job and job.get("job_url"):
            meta_parts.append(f"[View]({job['job_url']})")
        if meta_parts:
            st.caption(" | ".join(meta_parts))

    with col2:
        if app.get("error_message"):
            st.caption(f"Error: {app['error_message']}")
