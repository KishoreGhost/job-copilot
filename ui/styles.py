"""
Premium dark command-center design system.
All custom CSS injected via st.markdown(unsafe_allow_html=True).
"""

# ── Color Palette ─────────────────────────────────────────────────

COLORS = {
    "bg": "#0a0e1a",
    "surface": "#111827",
    "surface_elevated": "#1e293b",
    "primary": "#00d4ff",
    "secondary": "#f59e0b",
    "success": "#10b981",
    "danger": "#ef4444",
    "text": "#e2e8f0",
    "text_muted": "#94a3b8",
    "gradient_start": "#00d4ff",
    "gradient_end": "#6366f1",
    "border": "#1e293b",
}


def inject_global_css():
    """Return the full CSS block to inject via st.markdown."""
    return f"""
<style>
/* ── Google Fonts ─────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap');

/* ── Global Overrides ─────────────────────────────────────── */
.stApp {{
    background: {COLORS['bg']};
    color: {COLORS['text']};
    font-family: 'Plus Jakarta Sans', sans-serif;
}}

/* Sidebar */
section[data-testid="stSidebar"] {{
    background: {COLORS['surface']};
    border-right: 1px solid {COLORS['border']};
}}
section[data-testid="stSidebar"] .stMarkdown p,
section[data-testid="stSidebar"] .stMarkdown li,
section[data-testid="stSidebar"] span {{
    color: {COLORS['text_muted']};
}}

/* Headers */
h1, h2, h3, h4, h5, h6,
.stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {{
    font-family: 'Syne', sans-serif !important;
    color: {COLORS['text']} !important;
}}
h1, .stMarkdown h1 {{
    font-weight: 800 !important;
    letter-spacing: -0.02em;
}}

/* Inputs */
.stTextInput > div > div > input,
.stNumberInput > div > div > input,
.stTextArea > div > div > textarea,
.stSelectbox > div > div > div {{
    background: {COLORS['surface']} !important;
    color: {COLORS['text']} !important;
    border: 1px solid {COLORS['border']} !important;
    border-radius: 8px !important;
}}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {{
    border-color: {COLORS['primary']} !important;
    box-shadow: 0 0 0 2px {COLORS['primary']}33 !important;
}}

/* Buttons */
.stButton > button {{
    background: {COLORS['surface_elevated']} !important;
    color: {COLORS['text']} !important;
    border: 1px solid {COLORS['border']} !important;
    border-radius: 8px !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 600 !important;
    padding: 0.5rem 1.25rem !important;
    transition: all 0.2s ease !important;
}}
.stButton > button:hover {{
    border-color: {COLORS['primary']} !important;
    box-shadow: 0 0 15px {COLORS['primary']}22 !important;
    transform: translateY(-1px) !important;
}}
.stButton > button[kind="primary"],
button[data-testid="stFormSubmitButton"] > button {{
    background: linear-gradient(135deg, {COLORS['gradient_start']}, {COLORS['gradient_end']}) !important;
    color: #fff !important;
    border: none !important;
}}

/* Divider */
hr {{
    border-color: {COLORS['border']} !important;
    opacity: 0.5;
}}

/* Metrics */
div[data-testid="stMetric"] {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
    padding: 1rem;
}}
div[data-testid="stMetric"] label {{
    color: {COLORS['text_muted']} !important;
}}
div[data-testid="stMetric"] div[data-testid="stMetricValue"] {{
    color: {COLORS['text']} !important;
    font-family: 'Syne', sans-serif !important;
}}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {{
    gap: 0;
    border-bottom: 1px solid {COLORS['border']};
}}
.stTabs [data-baseweb="tab"] {{
    color: {COLORS['text_muted']};
    border-bottom: 2px solid transparent;
    font-family: 'Plus Jakarta Sans', sans-serif;
}}
.stTabs [aria-selected="true"] {{
    color: {COLORS['primary']} !important;
    border-bottom-color: {COLORS['primary']} !important;
}}

/* Expander */
.streamlit-expanderHeader {{
    background: {COLORS['surface']} !important;
    color: {COLORS['text']} !important;
    border-radius: 8px !important;
}}

/* Alerts */
.stAlert {{
    border-radius: 8px !important;
}}
div[data-testid="stNotification"] {{
    border-radius: 8px !important;
}}

/* File uploader */
section[data-testid="stFileUploader"] {{
    border: 2px dashed {COLORS['border']} !important;
    border-radius: 12px !important;
    background: {COLORS['surface']} !important;
}}

/* Scrollbar */
::-webkit-scrollbar {{
    width: 6px;
    height: 6px;
}}
::-webkit-scrollbar-track {{
    background: {COLORS['bg']};
}}
::-webkit-scrollbar-thumb {{
    background: {COLORS['surface_elevated']};
    border-radius: 3px;
}}
::-webkit-scrollbar-thumb:hover {{
    background: {COLORS['primary']};
}}

/* ── Custom Component Classes ─────────────────────────────── */

.page-header {{
    padding: 1.5rem 0 1rem 0;
    margin-bottom: 1.5rem;
    border-bottom: 1px solid {COLORS['border']};
}}
.page-header h1 {{
    font-family: 'Syne', sans-serif !important;
    font-weight: 800 !important;
    font-size: 2rem !important;
    background: linear-gradient(135deg, {COLORS['gradient_start']}, {COLORS['gradient_end']});
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 0.25rem !important;
}}
.page-header .subtitle {{
    color: {COLORS['text_muted']};
    font-size: 0.95rem;
}}

.metric-card {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 14px;
    padding: 1.25rem;
    transition: all 0.2s ease;
}}
.metric-card:hover {{
    border-color: {COLORS['primary']}44;
    box-shadow: 0 4px 20px {COLORS['primary']}11;
}}
.metric-card .metric-value {{
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 2rem;
    color: {COLORS['text']};
    line-height: 1.1;
}}
.metric-card .metric-label {{
    color: {COLORS['text_muted']};
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-top: 0.35rem;
}}
.metric-card.cyan .metric-value {{ color: {COLORS['primary']}; }}
.metric-card.amber .metric-value {{ color: {COLORS['secondary']}; }}
.metric-card.green .metric-value {{ color: {COLORS['success']}; }}
.metric-card.red .metric-value {{ color: {COLORS['danger']}; }}

.job-card {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 0.75rem;
    transition: all 0.2s ease;
}}
.job-card:hover {{
    border-color: {COLORS['primary']}44;
    box-shadow: 0 2px 15px {COLORS['primary']}0d;
}}
.job-card .job-title {{
    font-family: 'Syne', sans-serif;
    font-weight: 600;
    font-size: 1.1rem;
    color: {COLORS['text']};
    margin-bottom: 0.35rem;
}}
.job-card .job-company {{
    color: {COLORS['primary']};
    font-weight: 500;
    font-size: 0.95rem;
}}
.job-card .job-meta {{
    color: {COLORS['text_muted']};
    font-size: 0.85rem;
    margin-top: 0.35rem;
}}

.status-badge {{
    display: inline-block;
    padding: 0.2rem 0.7rem;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}}
.badge-pending {{
    background: {COLORS['secondary']}22;
    color: {COLORS['secondary']};
    border: 1px solid {COLORS['secondary']}44;
}}
.badge-approved {{
    background: {COLORS['primary']}22;
    color: {COLORS['primary']};
    border: 1px solid {COLORS['primary']}44;
}}
.badge-rejected {{
    background: {COLORS['danger']}22;
    color: {COLORS['danger']};
    border: 1px solid {COLORS['danger']}44;
}}
.badge-applied, .badge-submitted {{
    background: {COLORS['success']}22;
    color: {COLORS['success']};
    border: 1px solid {COLORS['success']}44;
}}
.badge-failed {{
    background: {COLORS['danger']}22;
    color: {COLORS['danger']};
    border: 1px solid {COLORS['danger']}44;
}}

.empty-state {{
    text-align: center;
    padding: 3rem 1rem;
    color: {COLORS['text_muted']};
}}
.empty-state .empty-icon {{
    font-size: 3rem;
    margin-bottom: 0.75rem;
    opacity: 0.5;
}}
.empty-state .empty-title {{
    font-family: 'Syne', sans-serif;
    font-weight: 600;
    font-size: 1.25rem;
    color: {COLORS['text']};
    margin-bottom: 0.5rem;
}}

.step-indicator {{
    display: flex;
    gap: 0;
    margin-bottom: 2rem;
}}
.step {{
    flex: 1;
    text-align: center;
    padding: 0.75rem 0.5rem;
    border-bottom: 3px solid {COLORS['border']};
    color: {COLORS['text_muted']};
    font-size: 0.85rem;
    font-weight: 500;
}}
.step.active {{
    border-bottom-color: {COLORS['primary']};
    color: {COLORS['primary']};
}}
.step.done {{
    border-bottom-color: {COLORS['success']};
    color: {COLORS['success']};
}}

.card-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 1rem;
}}

.setup-section {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
    padding: 1.5rem;
    margin-bottom: 1rem;
}}
.setup-section h3 {{
    font-family: 'Syne', sans-serif !important;
    color: {COLORS['text']} !important;
    margin-bottom: 1rem !important;
}}

.toggle-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.75rem 0;
    border-bottom: 1px solid {COLORS['border']};
}}
.toggle-row:last-child {{
    border-bottom: none;
}}
.toggle-label {{
    color: {COLORS['text']};
    font-weight: 500;
}}
.toggle-status {{
    font-size: 0.85rem;
}}
.toggle-status.online {{ color: {COLORS['success']}; }}
.toggle-status.offline {{ color: {COLORS['danger']}; }}
</style>
"""
