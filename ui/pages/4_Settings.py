import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

import streamlit as st
import requests

st.set_page_config(page_title="Settings | Job Copilot", layout="wide")

from ui.styles import inject_global_css
from ui.components import page_header

st.markdown(inject_global_css(), unsafe_allow_html=True)

API_BASE = "http://localhost:8000"

page_header("Settings", "System configuration and status")

# ── Scheduler ─────────────────────────────────────────────────────

st.markdown('<div class="setup-section"><h3>Auto-Scrape Scheduler</h3>', unsafe_allow_html=True)

try:
    resp = requests.get(f"{API_BASE}/schedule/status", timeout=5)
    if resp.status_code == 200:
        sched = resp.json()

        st.markdown(
            f'<div class="toggle-row">'
            f'<span class="toggle-label">Scheduler Status</span>'
            f'<span class="toggle-status {"online" if sched["is_running"] else "offline"}">'
            f'{"Running" if sched["is_running"] else "Stopped"}'
            f'</span></div>'
            f'<div class="toggle-row">'
            f'<span class="toggle-label">Interval</span>'
            f'<span style="color:#94a3b8;">{sched["interval_minutes"]} minutes</span>'
            f'</div>'
            f'<div class="toggle-row">'
            f'<span class="toggle-label">Next Run</span>'
            f'<span style="color:#94a3b8;">{sched.get("next_run") or "N/A"}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        c1, c2 = st.columns(2)
        with c1:
            if not sched["is_running"]:
                if st.button("Start Auto-Scrape", type="primary", use_container_width=True):
                    r = requests.post(f"{API_BASE}/schedule/start")
                    if r.status_code == 200:
                        st.success("Scheduler started!")
                        st.rerun()
        with c2:
            if sched["is_running"]:
                if st.button("Stop Auto-Scrape", use_container_width=True):
                    r = requests.post(f"{API_BASE}/schedule/stop")
                    if r.status_code == 200:
                        st.info("Scheduler stopped.")
                        st.rerun()
except requests.ConnectionError:
    st.error("Backend not running.")

st.markdown("</div>", unsafe_allow_html=True)

# ── Ollama Status ─────────────────────────────────────────────────

st.markdown('<div class="setup-section"><h3>Local LLM (Ollama)</h3>', unsafe_allow_html=True)

try:
    resp = requests.get(f"{API_BASE}/ollama/status", timeout=5)
    if resp.status_code == 200:
        ollama = resp.json()
        is_running = ollama["status"] == "running"
        models = ollama.get("models", [])

        st.markdown(
            f'<div class="toggle-row">'
            f'<span class="toggle-label">Ollama Status</span>'
            f'<span class="toggle-status {"online" if is_running else "offline"}">'
            f'{"Running" if is_running else "Stopped"}'
            f'</span></div>',
            unsafe_allow_html=True,
        )

        if is_running and models:
            st.markdown(
                f'<div class="toggle-row">'
                f'<span class="toggle-label">Models</span>'
                f'<span style="color:#94a3b8;">{", ".join(models)}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
        elif is_running:
            st.warning("No models installed. Run: `ollama pull mistral`")
        else:
            st.info("Start Ollama: `ollama serve` then `ollama pull mistral`")
except requests.ConnectionError:
    st.error("Backend not running.")

st.markdown("</div>", unsafe_allow_html=True)

# ── Connected Platforms ───────────────────────────────────────────

st.markdown('<div class="setup-section"><h3>Connected Platforms</h3>', unsafe_allow_html=True)

try:
    resp = requests.get(f"{API_BASE}/platforms", timeout=5)
    if resp.status_code == 200:
        platforms = resp.json()
        if platforms:
            for p in platforms:
                is_active = p["is_active"]
                st.markdown(
                    f'<div class="toggle-row">'
                    f'<span class="toggle-label">{p["platform"].title()}</span>'
                    f'<span class="toggle-status {"online" if is_active else "offline"}">'
                    f'{"Active" if is_active else "Inactive"}'
                    f'</span></div>',
                    unsafe_allow_html=True,
                )
                if p.get("last_verified"):
                    st.caption(f"Last verified: {p['last_verified']}")
        else:
            st.info("No platforms connected. Go to Onboarding to add one.")
except requests.ConnectionError:
    st.error("Backend not running.")

st.markdown("</div>", unsafe_allow_html=True)

# ── Info ──────────────────────────────────────────────────────────

st.markdown('<div class="setup-section"><h3>How It Works</h3>', unsafe_allow_html=True)

st.markdown("""
1. **Onboarding** -- Upload resume, enter preferences, connect platforms
2. **Auto-Scrape** -- Bot searches for matching jobs on schedule
3. **Dashboard** -- Review scraped jobs, approve or reject
4. **Apply** -- Approved jobs are auto-applied via Selenium
5. **Notifications** -- Get email digests of new matches

**Rate limit:** Max 25 applications per day per platform.
""")

st.markdown("</div>", unsafe_allow_html=True)
