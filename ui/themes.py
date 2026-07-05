"""UI theme stylesheets for the Streamlit dashboard."""

THEME_OPTIONS = [
    "Deep Space (Dark)",
    "Professional Light",
    "Midnight Indigo",
    "Clean Minimal",
]

_BASE_FONT = """
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap');
    html, body, .stText, p, li, h1, h2, h3, h4, h5, h6 {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
    }
"""

_SHARED = """
    .brand-header { font-size: 22px; font-weight: 700; letter-spacing: -0.025em; }
    .brand-subtitle { font-size: 12px; font-weight: 500; margin-top: 4px; }
    .custom-card { border-radius: 12px; padding: 24px; margin-bottom: 20px; }
    .metric-card { border-radius: 12px !important; padding: 20px !important; text-align: center; }
    .metric-value { font-size: 2.25rem; font-weight: 700; line-height: 1; }
    .metric-label { font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; margin-top: 8px; font-weight: 600; }
    .stButton>button { border-radius: 8px !important; border: none !important; font-weight: 600 !important; padding: 10px 24px !important; transition: all 0.2s ease !important; }
    .status-pill { padding: 8px 12px; border-radius: 8px; font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; margin-top: 10px; text-align: center; }
    .badge-new, .badge-saved, .badge-applied, .badge-interview, .badge-rejected, .badge-offer {
        border-radius: 6px; padding: 3px 8px; font-size: 10px; font-weight: 700; text-transform: uppercase; display: inline-block;
    }
    .relevance-tag { font-weight: 600; padding: 2px 8px; border-radius: 6px; font-size: 12px; display: inline-block; }
    .privacy-notice { border-radius: 8px; padding: 12px 16px; font-size: 13px; margin-bottom: 16px; }

    /* Hide Streamlit header/hamburger menu to remove theme options from right popup */
    [data-testid="stHeader"] {
        display: none !important;
    }
    #MainMenu {
        visibility: hidden !important;
    }
"""

THEMES = {
    "Deep Space (Dark)": _BASE_FONT + _SHARED + """
    .stApp { background-color: #0b0f19; color: #f1f5f9; }
    [data-testid="stSidebar"] { background-color: #070a13 !important; border-right: 1px solid #1e293b; }
    .brand-header { color: #3b82f6; }
    .brand-subtitle { color: #64748b; }
    .custom-card, .metric-card { background-color: #131a2c; border: 1px solid #1e293b; color: #f1f5f9 !important; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); }
    .metric-value { color: #3b82f6; }
    .metric-label { color: #94a3b8; }
    .stButton>button { background-color: #3b82f6 !important; color: white !important; }
    .stButton>button:hover { background-color: #2563eb !important; box-shadow: 0 0 16px rgba(59,130,246,0.4) !important; }
    .status-success { background-color: rgba(16,185,129,0.1); color: #10b981; border: 1px solid rgba(16,185,129,0.2); }
    .status-error { background-color: rgba(239,68,68,0.1); color: #ef4444; border: 1px solid rgba(239,68,68,0.2); }
    .status-info { background-color: rgba(100,116,139,0.1); color: #94a3b8; border: 1px solid rgba(100,116,139,0.2); }
    .badge-new { background-color: rgba(16,185,129,0.15); color: #10b981; border: 1px solid rgba(16,185,129,0.3); }
    .badge-saved { background-color: rgba(245,158,11,0.15); color: #f59e0b; border: 1px solid rgba(245,158,11,0.3); }
    .badge-applied { background-color: rgba(59,130,246,0.15); color: #3b82f6; border: 1px solid rgba(59,130,246,0.3); }
    .relevance-tag { color: #60a5fa; background-color: rgba(96,165,250,0.1); border: 1px solid rgba(96,165,250,0.2); }
    .privacy-notice { background: rgba(59,130,246,0.08); border: 1px solid rgba(59,130,246,0.2); color: #cbd5e1; }
    """,
    "Professional Light": _BASE_FONT + _SHARED + """
    .stApp { background-color: #f1f5f9 !important; color: #0f172a !important; }
    [data-testid="stSidebar"] { background-color: #ffffff !important; border-right: 1px solid #cbd5e1 !important; }
    h1,h2,h3,h4,h5,h6,[data-testid="stMarkdownContainer"] p { color: #0f172a !important; }
    [data-testid="stSidebar"] label,[data-testid="stSidebar"] p,[data-testid="stSidebar"] span { color: #334155 !important; }
    .brand-header { color: #1d4ed8; }
    .brand-subtitle { color: #64748b; }
    .custom-card, .metric-card { background-color: #ffffff; border: 1px solid #cbd5e1; color: #0f172a !important; box-shadow: 0 1px 3px rgba(15,23,42,0.06); }
    .metric-value { color: #1d4ed8; }
    .metric-label { color: #64748b; }
    .stButton>button { background-color: #1d4ed8 !important; color: white !important; }
    .stButton>button:hover { background-color: #1e40af !important; }
    .status-success { background-color: #dcfce7; color: #166534; border: 1px solid #86efac; }
    .status-error { background-color: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
    .status-info { background-color: #e2e8f0; color: #475569; border: 1px solid #cbd5e1; }
    .badge-new { background-color: #dcfce7; color: #166534; border: 1px solid #86efac; }
    .badge-saved { background-color: #fef9c3; color: #854d0e; border: 1px solid #fde047; }
    .badge-applied { background-color: #dbeafe; color: #1e40af; border: 1px solid #93c5fd; }
    .relevance-tag { color: #1d4ed8; background-color: #dbeafe; border: 1px solid #93c5fd; }
    .privacy-notice { background: #eff6ff; border: 1px solid #bfdbfe; color: #1e3a8a; }
    div[data-testid="stTextInput"] input, div[data-baseweb="select"] > div { background-color: #ffffff !important; color: #0f172a !important; border: 1px solid #cbd5e1 !important; }
    """,
    "Midnight Indigo": _BASE_FONT + _SHARED + """
    .stApp { background: linear-gradient(180deg, #0f0a1f 0%, #1a1033 100%); color: #ede9fe; }
    [data-testid="stSidebar"] { background-color: #0c0618 !important; border-right: 1px solid #312e81; }
    .brand-header { color: #a78bfa; }
    .brand-subtitle { color: #8b5cf6; }
    .custom-card, .metric-card { background-color: rgba(49,46,129,0.35); border: 1px solid #4338ca; color: #ede9fe !important; }
    .metric-value { color: #c4b5fd; }
    .metric-label { color: #a5b4fc; }
    .stButton>button { background: linear-gradient(135deg, #7c3aed, #6366f1) !important; color: white !important; }
    .status-success { background-color: rgba(16,185,129,0.15); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.3); }
    .status-error { background-color: rgba(239,68,68,0.15); color: #fca5a5; border: 1px solid rgba(239,68,68,0.3); }
    .status-info { background-color: rgba(129,140,248,0.15); color: #c7d2fe; border: 1px solid rgba(129,140,248,0.3); }
    .relevance-tag { color: #ddd6fe; background-color: rgba(124,58,237,0.25); border: 1px solid #7c3aed; }
    .privacy-notice { background: rgba(124,58,237,0.12); border: 1px solid #6d28d9; color: #ddd6fe; }
    """,
    "Clean Minimal": _BASE_FONT + _SHARED + """
    .stApp { background-color: #fafafa !important; color: #171717 !important; }
    [data-testid="stSidebar"] { background-color: #ffffff !important; border-right: 1px solid #e5e5e5 !important; }
    .brand-header { color: #171717; font-weight: 800; }
    .brand-subtitle { color: #737373; }
    .custom-card, .metric-card { background-color: #ffffff; border: 1px solid #e5e5e5; color: #171717 !important; box-shadow: none; border-radius: 8px; }
    .metric-value { color: #171717; }
    .metric-label { color: #737373; }
    .stButton>button { background-color: #171717 !important; color: white !important; border-radius: 6px !important; }
    .stButton>button:hover { background-color: #404040 !important; }
    .status-success { background-color: #f0fdf4; color: #15803d; border: 1px solid #bbf7d0; }
    .status-error { background-color: #fef2f2; color: #b91c1c; border: 1px solid #fecaca; }
    .status-info { background-color: #f5f5f5; color: #525252; border: 1px solid #e5e5e5; }
    .relevance-tag { color: #404040; background-color: #f5f5f5; border: 1px solid #d4d4d4; }
    .privacy-notice { background: #f5f5f5; border: 1px solid #e5e5e5; color: #525252; }
    """,
}


def get_theme_css(theme_name: str) -> str:
    return THEMES.get(theme_name, THEMES["Deep Space (Dark)"])
