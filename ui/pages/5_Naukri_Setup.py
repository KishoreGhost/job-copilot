import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

import streamlit as st
import requests

st.set_page_config(page_title="Naukri Setup | Job Copilot", layout="wide")

from ui.styles import inject_global_css
from ui.components import page_header, metric_card, status_badge, empty_state

st.markdown(inject_global_css(), unsafe_allow_html=True)

API_BASE = "http://localhost:8000"

page_header("Naukri Auto-Setup", "Auto-fill your Naukri profile from your resume")

# ── Pre-checks ────────────────────────────────────────────────────

user = None
has_resume = False
has_naukri = False

try:
    resp = requests.get(f"{API_BASE}/user", timeout=5)
    if resp.status_code == 200:
        user = resp.json()
        has_resume = bool(user.get("resume_path"))
except requests.ConnectionError:
    st.error("Backend not running.")
    st.stop()

try:
    plat_resp = requests.get(f"{API_BASE}/platforms", timeout=5)
    if plat_resp.status_code == 200:
        for p in plat_resp.json():
            if p["platform"] == "naukri" and p["is_active"]:
                has_naukri = True
except Exception:
    pass

# ── Status Checks ─────────────────────────────────────────────────

st.markdown('<div class="setup-section"><h3>Prerequisites</h3>', unsafe_allow_html=True)

checks = [
    ("User Profile", user is not None and user.get("is_onboarded")),
    ("Resume Uploaded", has_resume),
    ("Naukri Connected", has_naukri),
]

for label, ok in checks:
    status_class = "online" if ok else "offline"
    status_text = "Ready" if ok else "Missing"
    st.markdown(
        f'<div class="toggle-row">'
        f'<span class="toggle-label">{label}</span>'
        f'<span class="toggle-status {status_class}">{status_text}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

st.markdown("</div>", unsafe_allow_html=True)

all_ready = all(ok for _, ok in checks)

if not all_ready:
    missing = [label for label, ok in checks if not ok]
    st.warning(f"Complete these first: {', '.join(missing)}. Go to **Onboarding**.")
    st.stop()

# ── Resume Preview ────────────────────────────────────────────────

st.markdown('<div class="setup-section"><h3>Parsed Resume Preview</h3>', unsafe_allow_html=True)

# Parse the resume for preview
parsed_preview = None
try:
    # We'll parse on client side for preview using the API's resume text
    if user and user.get("resume_path"):
        st.info("Your resume will be parsed to extract: name, skills, experience, education, and summary.")
        st.markdown(
            "The bot will auto-fill the following Naukri profile sections:\n"
            "- Resume upload (PDF)\n"
            "- Resume headline\n"
            "- Profile summary\n"
            "- Key skills\n"
            "- Work experience\n"
            "- Education"
        )
except Exception:
    pass

st.markdown("</div>", unsafe_allow_html=True)

# ── Run Setup ─────────────────────────────────────────────────────

st.markdown('<div class="setup-section"><h3>Run Auto-Setup</h3>', unsafe_allow_html=True)

st.warning(
    "This will open a browser window, log into Naukri, and auto-fill your profile. "
    "You may need to manually enter an OTP if prompted."
)

if st.button("Start Naukri Auto-Setup", type="primary", use_container_width=True):
    with st.spinner("Setting up Naukri profile... This may take a few minutes."):
        try:
            resp = requests.post(
                f"{API_BASE}/platforms/naukri/setup-profile",
                timeout=300,
            )
            if resp.status_code == 200:
                result = resp.json()
                sections = result.get("sections", {})

                # Show results
                if result["status"] == "completed":
                    st.success(result["message"])
                elif result["status"] == "partial":
                    st.warning(result["message"])
                else:
                    st.error(result["message"])

                # Section-by-section results
                st.markdown("<br>", unsafe_allow_html=True)
                for section, status in sections.items():
                    display_name = section.replace("_", " ").title()
                    if status == "success":
                        st.markdown(
                            f'<div class="toggle-row">'
                            f'<span class="toggle-label">{display_name}</span>'
                            f'<span class="toggle-status online">Success</span>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f'<div class="toggle-row">'
                            f'<span class="toggle-label">{display_name}</span>'
                            f'<span class="toggle-status offline">{status}</span>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
            else:
                st.error(f"Setup failed: {resp.text}")
        except requests.Timeout:
            st.warning("Setup is taking longer than expected. The browser may still be running.")
        except requests.ConnectionError:
            st.error("Backend not running.")

st.markdown("</div>", unsafe_allow_html=True)
