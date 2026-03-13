import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

import streamlit as st
import requests

st.set_page_config(page_title="Dashboard | Job Copilot", layout="wide")

from ui.styles import inject_global_css
from ui.components import page_header, metric_card, status_badge, empty_state

st.markdown(inject_global_css(), unsafe_allow_html=True)

API_BASE = "http://localhost:8000"

page_header("Dashboard", "Review scraped jobs, approve, and apply")

# ── Top Bar: Scrape + Metrics ─────────────────────────────────────

top1, top2 = st.columns([3, 1])
with top2:
    if st.button("Scrape Now", type="primary", use_container_width=True):
        with st.spinner("Scraping Naukri..."):
            try:
                resp = requests.post(
                    f"{API_BASE}/scrape",
                    json={"platform": "naukri"},
                    timeout=120,
                )
                if resp.status_code == 200:
                    result = resp.json()
                    st.success(f"Found {result['jobs_found']} jobs, {result['new_jobs']} new!")
                else:
                    st.error(f"Scrape failed: {resp.text}")
            except requests.ConnectionError:
                st.error("Backend not running.")
            except requests.Timeout:
                st.warning("Scrape is taking long. Check back soon.")

# ── Filters ───────────────────────────────────────────────────────

st.markdown("<br>", unsafe_allow_html=True)

fc1, fc2, fc3 = st.columns([2, 2, 4])
with fc1:
    status_filter = st.selectbox(
        "Status",
        ["All", "pending_review", "approved", "rejected", "applied"],
        label_visibility="collapsed",
    )
with fc2:
    platform_filter = st.selectbox(
        "Platform",
        ["All", "naukri"],
        label_visibility="collapsed",
    )

# ── Fetch Jobs ────────────────────────────────────────────────────

try:
    params = {}
    if status_filter != "All":
        params["status"] = status_filter
    if platform_filter != "All":
        params["platform"] = platform_filter

    resp = requests.get(f"{API_BASE}/jobs", params=params, timeout=10)
    if resp.status_code != 200:
        st.error("Failed to fetch jobs.")
        st.stop()

    jobs = resp.json()
except requests.ConnectionError:
    st.error("Backend not running.")
    st.stop()

# ── Job count metrics ─────────────────────────────────────────────

pending_jobs = [j for j in jobs if j["status"] == "pending_review"]
approved_jobs = [j for j in jobs if j["status"] == "approved"]

mc1, mc2, mc3, mc4 = st.columns(4)
with mc1:
    metric_card("Total", len(jobs), "cyan")
with mc2:
    metric_card("Pending", len(pending_jobs), "amber")
with mc3:
    metric_card("Approved", len(approved_jobs), "green")
with mc4:
    metric_card("Rejected", sum(1 for j in jobs if j["status"] == "rejected"), "red")

st.markdown("<br>", unsafe_allow_html=True)

# ── Bulk Actions ──────────────────────────────────────────────────

if pending_jobs:
    ba1, ba2, ba3 = st.columns([2, 2, 6])
    with ba1:
        if st.button(f"Approve All ({len(pending_jobs)})", use_container_width=True):
            success = 0
            for j in pending_jobs:
                r = requests.post(f"{API_BASE}/jobs/{j['id']}/approve")
                if r.status_code == 200:
                    success += 1
            st.success(f"Approved {success} jobs!")
            st.rerun()
    with ba2:
        if st.button(f"Reject All ({len(pending_jobs)})", use_container_width=True):
            success = 0
            for j in pending_jobs:
                r = requests.post(f"{API_BASE}/jobs/{j['id']}/reject")
                if r.status_code == 200:
                    success += 1
            st.info(f"Rejected {success} jobs.")
            st.rerun()

if not jobs:
    empty_state("~", "No jobs found", "Click 'Scrape Now' to search for jobs.")
    st.stop()

st.markdown("<br>", unsafe_allow_html=True)

# ── Job Cards ─────────────────────────────────────────────────────

for job in jobs:
    with st.container():
        st.markdown(
            f'<div class="job-card">'
            f'<div style="display:flex;justify-content:space-between;align-items:flex-start;">'
            f'<div>'
            f'<div class="job-title">{job["title"]}</div>'
            f'<div class="job-company">{job.get("company", "")}</div>'
            f'</div>'
            f'<div>{status_badge(job["status"])}</div>'
            f'</div></div>',
            unsafe_allow_html=True,
        )

        meta_parts = []
        if job.get("location"):
            meta_parts.append(job["location"])
        if job.get("salary"):
            meta_parts.append(job["salary"])
        if job.get("experience_required"):
            meta_parts.append(job["experience_required"])

        col_info, col_actions = st.columns([4, 2])

        with col_info:
            if meta_parts:
                st.caption(" | ".join(meta_parts))
            if job.get("job_url"):
                st.markdown(f"[View on {job['platform'].title()}]({job['job_url']})")

        with col_actions:
            ac1, ac2 = st.columns(2)
            if job["status"] == "pending_review":
                with ac1:
                    if st.button("Approve", key=f"approve_{job['id']}", use_container_width=True):
                        requests.post(f"{API_BASE}/jobs/{job['id']}/approve")
                        st.rerun()
                with ac2:
                    if st.button("Reject", key=f"reject_{job['id']}", use_container_width=True):
                        requests.post(f"{API_BASE}/jobs/{job['id']}/reject")
                        st.rerun()
            elif job["status"] == "approved":
                with ac1:
                    if st.button("Apply", key=f"apply_{job['id']}", type="primary", use_container_width=True):
                        with st.spinner("Applying..."):
                            r = requests.post(f"{API_BASE}/jobs/{job['id']}/apply", timeout=60)
                            if r.status_code == 200:
                                result = r.json()
                                if result["status"] == "submitted":
                                    st.success("Applied!")
                                else:
                                    st.warning(f"{result['status']}: {result.get('error_message', '')}")
                            else:
                                st.error(f"Failed: {r.text}")
                        st.rerun()

        # Resume tailoring
        if job["status"] in ("pending_review", "approved"):
            with st.expander("Tailor Resume"):
                if st.button("Generate", key=f"tailor_{job['id']}"):
                    with st.spinner("Tailoring with local LLM..."):
                        r = requests.post(
                            f"{API_BASE}/resume/tailor",
                            json={"job_id": job["id"]},
                            timeout=120,
                        )
                        if r.status_code == 200:
                            result = r.json()
                            st.text_area(
                                "Tailored Resume",
                                value=result["tailored_text"],
                                height=300,
                                key=f"tailored_{job['id']}",
                            )
                        else:
                            st.error(f"Failed: {r.text}")
