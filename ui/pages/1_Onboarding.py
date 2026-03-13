import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

import streamlit as st
import requests

st.set_page_config(page_title="Onboarding | Job Copilot", layout="wide")

from ui.styles import inject_global_css
from ui.components import page_header, step_indicator

st.markdown(inject_global_css(), unsafe_allow_html=True)

API_BASE = "http://localhost:8000"

page_header("Onboarding", "Set up your profile, upload resume, and connect platforms")

# Determine current step
existing = {}
has_resume = False
has_platform = False
try:
    resp = requests.get(f"{API_BASE}/user", timeout=5)
    if resp.status_code == 200:
        existing = resp.json()
        has_resume = bool(existing.get("resume_path"))
except requests.ConnectionError:
    st.error("Backend not running. Start it first.")
    st.stop()

try:
    plat_resp = requests.get(f"{API_BASE}/platforms", timeout=5)
    if plat_resp.status_code == 200 and plat_resp.json():
        has_platform = True
except Exception:
    pass

current_step = 0
if existing.get("is_onboarded"):
    current_step = 1
if has_resume:
    current_step = 2
if has_platform:
    current_step = 3

step_indicator(["Profile", "Resume", "Platforms"], min(current_step, 2))

# ── Step 1: Profile ──────────────────────────────────────────────

st.markdown(
    '<div class="setup-section"><h3>1. Your Profile</h3>',
    unsafe_allow_html=True,
)

with st.form("profile_form"):
    c1, c2 = st.columns(2)
    with c1:
        name = st.text_input("Full Name", value=existing.get("name", ""))
        email = st.text_input("Email", value=existing.get("email", ""))
        phone = st.text_input("Phone (optional)", value=existing.get("phone", "") or "")
    with c2:
        keywords = st.text_input(
            "Job Keywords (comma-separated)",
            value=", ".join(existing.get("job_keywords", [])),
            placeholder="python, data engineer, backend developer",
        )
        locations = st.text_input(
            "Preferred Locations (comma-separated)",
            value=", ".join(existing.get("job_locations", [])),
            placeholder="bangalore, remote, hyderabad",
        )
        experience = st.number_input(
            "Years of Experience",
            min_value=0, max_value=30,
            value=existing.get("experience_years", 0),
        )

    notification_email = st.text_input(
        "Notification Email",
        value=existing.get("notification_email", "") or existing.get("email", ""),
        help="Email where job alerts will be sent",
    )

    submitted = st.form_submit_button("Save Profile", type="primary")

    if submitted:
        if not name or not email:
            st.error("Name and email are required.")
        else:
            payload = {
                "name": name,
                "email": email,
                "phone": phone or None,
                "job_keywords": [k.strip() for k in keywords.split(",") if k.strip()],
                "job_locations": [l.strip() for l in locations.split(",") if l.strip()],
                "experience_years": experience,
                "notification_email": notification_email or None,
            }
            resp = requests.post(f"{API_BASE}/onboard", json=payload)
            if resp.status_code == 200:
                st.success("Profile saved!")
                st.rerun()
            else:
                st.error(f"Error: {resp.text}")

st.markdown("</div>", unsafe_allow_html=True)

# ── Step 2: Resume Upload ────────────────────────────────────────

st.markdown(
    '<div class="setup-section"><h3>2. Upload Resume</h3>',
    unsafe_allow_html=True,
)

if has_resume:
    st.markdown(
        '<span class="status-badge badge-applied">Resume Uploaded</span>',
        unsafe_allow_html=True,
    )

uploaded_file = st.file_uploader("Upload your resume (PDF)", type=["pdf"])
if uploaded_file:
    if st.button("Upload Resume", type="primary"):
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
        resp = requests.post(f"{API_BASE}/resume/upload", files=files)
        if resp.status_code == 200:
            result = resp.json()
            st.success(f"Resume uploaded! Extracted {result['text_length']} characters.")
            st.rerun()
        else:
            st.error(f"Upload failed: {resp.text}")

st.markdown("</div>", unsafe_allow_html=True)

# ── Step 3: Platform Credentials ────────────────────────────────

st.markdown(
    '<div class="setup-section"><h3>3. Connect Job Platforms</h3>',
    unsafe_allow_html=True,
)

platform = st.selectbox("Platform", ["naukri"])

with st.form("platform_form"):
    c1, c2 = st.columns(2)
    with c1:
        username = st.text_input(f"{platform.title()} Email/Username")
    with c2:
        password = st.text_input(f"{platform.title()} Password", type="password")
    connect = st.form_submit_button("Connect", type="primary")

    if connect:
        if not username or not password:
            st.error("Both fields are required.")
        else:
            resp = requests.post(
                f"{API_BASE}/platforms/{platform}/connect",
                json={"username": username, "password": password},
            )
            if resp.status_code == 200:
                st.success(f"Connected to {platform.title()}! Credentials encrypted.")
                st.rerun()
            else:
                st.error(f"Error: {resp.text}")

# Show connected platforms
try:
    resp = requests.get(f"{API_BASE}/platforms")
    if resp.status_code == 200:
        platforms = resp.json()
        if platforms:
            st.markdown("<br>", unsafe_allow_html=True)
            for p in platforms:
                status_class = "badge-applied" if p["is_active"] else "badge-failed"
                status_text = "Active" if p["is_active"] else "Inactive"
                st.markdown(
                    f'<div class="toggle-row">'
                    f'<span class="toggle-label">{p["platform"].title()}</span>'
                    f'<span class="status-badge {status_class}">{status_text}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
except Exception:
    pass

st.markdown("</div>", unsafe_allow_html=True)
