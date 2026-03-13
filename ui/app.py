import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import requests

st.set_page_config(
    page_title="Job Copilot",
    page_icon="briefcase",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui.styles import inject_global_css
from ui.components import page_header, metric_card, empty_state

st.markdown(inject_global_css(), unsafe_allow_html=True)

API_BASE = "http://localhost:8000"

page_header("Job Copilot", "AI-powered job application command center")

try:
    resp = requests.get(f"{API_BASE}/user", timeout=5)
    if resp.status_code == 200:
        user = resp.json()

        st.markdown(
            f'<p style="color:#94a3b8;margin-bottom:1.5rem;">'
            f'Welcome back, <span style="color:#00d4ff;font-weight:600;">{user["name"]}</span></p>',
            unsafe_allow_html=True,
        )

        # Fetch metrics
        pending = 0
        applied = 0
        approved = 0
        try:
            jobs_resp = requests.get(f"{API_BASE}/jobs", timeout=5)
            if jobs_resp.status_code == 200:
                all_jobs = jobs_resp.json()
                pending = sum(1 for j in all_jobs if j["status"] == "pending_review")
                approved = sum(1 for j in all_jobs if j["status"] == "approved")
        except Exception:
            pass

        try:
            apps_resp = requests.get(f"{API_BASE}/applications", timeout=5)
            if apps_resp.status_code == 200:
                applied = len(apps_resp.json())
        except Exception:
            pass

        sched_running = False
        try:
            sched_resp = requests.get(f"{API_BASE}/schedule/status", timeout=5)
            if sched_resp.status_code == 200:
                sched_running = sched_resp.json().get("is_running", False)
        except Exception:
            pass

        # Metric cards
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            metric_card("Pending Review", pending, "amber")
        with c2:
            metric_card("Approved", approved, "cyan")
        with c3:
            metric_card("Applied", applied, "green")
        with c4:
            metric_card(
                "Auto-Scrape",
                "Online" if sched_running else "Offline",
                "green" if sched_running else "red",
            )

        st.markdown("<br>", unsafe_allow_html=True)

        # Quick actions
        st.markdown(
            '<h3 style="font-family:Syne,sans-serif;color:#e2e8f0;">Quick Actions</h3>',
            unsafe_allow_html=True,
        )

        qa1, qa2, qa3 = st.columns(3)
        with qa1:
            if st.button("Scrape Now", use_container_width=True):
                with st.spinner("Scraping..."):
                    try:
                        r = requests.post(f"{API_BASE}/scrape", json={"platform": "naukri"}, timeout=120)
                        if r.status_code == 200:
                            res = r.json()
                            st.success(f"Found {res['jobs_found']} jobs, {res['new_jobs']} new!")
                        else:
                            st.error(f"Scrape failed: {r.text}")
                    except Exception as e:
                        st.error(str(e))
        with qa2:
            if st.button("View Dashboard", use_container_width=True):
                st.switch_page("pages/2_Dashboard.py")
        with qa3:
            if st.button("Settings", use_container_width=True):
                st.switch_page("pages/4_Settings.py")

        # Recent activity
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(
            '<h3 style="font-family:Syne,sans-serif;color:#e2e8f0;">Recent Jobs</h3>',
            unsafe_allow_html=True,
        )

        try:
            recent_resp = requests.get(f"{API_BASE}/jobs", timeout=5)
            if recent_resp.status_code == 200:
                recent_jobs = recent_resp.json()[:5]
                if recent_jobs:
                    from ui.components import job_card_html
                    for job in recent_jobs:
                        st.markdown(job_card_html(job), unsafe_allow_html=True)
                else:
                    empty_state(
                        "~",
                        "No jobs yet",
                        "Click 'Scrape Now' or set up auto-scrape to start finding jobs.",
                    )
        except Exception:
            pass

    else:
        empty_state(
            "+",
            "Welcome to Job Copilot",
            "Get started by completing onboarding in the sidebar.",
        )

except requests.ConnectionError:
    st.error(
        "Cannot connect to backend. Start it with:\n\n"
        "```\nuvicorn app.main:app --reload\n```"
    )
