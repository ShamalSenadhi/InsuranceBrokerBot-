"""Look and feel only: theme CSS, top navigation and small HTML helpers. No business logic lives here."""
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea { font-family: 'Inter', sans-serif !important; }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1rem; padding-bottom: 3rem; max-width: 1280px; }
h1, h2, h3 { letter-spacing: -0.02em; font-weight: 700; color: #1E1B4B; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #1E1B4B 0%, #3730A3 100%); }
[data-testid="stSidebar"] *:not(input):not(textarea):not(button):not(svg) { color: #EEF2FF; }
[data-testid="stSidebar"] .stButton button { background: #fff; color: #3730A3 !important; border: 0; font-weight: 600; }
[data-testid="stSidebar"] [data-baseweb="select"] * { color: #1F2937 !important; }
[data-testid="stMetric"] { background: #fff; border: 1px solid #E5E7EB; border-radius: 16px; padding: 14px 18px; box-shadow: 0 4px 14px rgba(30,27,75,.06); }
[data-testid="stMetricValue"] { font-weight: 800; color: #4338CA; }
[data-testid="stMetricLabel"] p { color: #6B7280; font-weight: 600; }
.stButton button, .stDownloadButton button { border-radius: 12px; font-weight: 600; transition: all .15s; }
.stButton button:hover, .stDownloadButton button:hover { transform: translateY(-1px); box-shadow: 0 6px 16px rgba(79,70,229,.25); }
[data-testid="stDataFrame"], [data-testid="stDataEditor"] { border-radius: 14px; overflow: hidden; border: 1px solid #E5E7EB; }
[data-testid="stChatMessage"] { background: #fff; border: 1px solid #E5E7EB; border-radius: 16px; box-shadow: 0 2px 10px rgba(30,27,75,.04); }
[data-testid="stExpander"] { background: #fff; border-radius: 14px; border: 1px solid #E5E7EB; }
.stTabs [data-baseweb="tab-list"] { gap: 6px; }
.stTabs [data-baseweb="tab"] { background: #fff; border-radius: 10px 10px 0 0; padding: 8px 16px; font-weight: 600; }
.stTabs [aria-selected="true"] { background: #EEF2FF; color: #4338CA; }
[data-testid="stForm"] { background: #fff; border-radius: 16px; border: 1px solid #E5E7EB; padding: 18px; }
.hero { background: linear-gradient(120deg, #4338CA 0%, #7C3AED 55%, #DB2777 100%); color: #fff; border-radius: 22px; padding: 30px 34px; margin: 4px 0 18px; box-shadow: 0 12px 30px rgba(67,56,202,.28); }
.hero h1 { color: #fff; margin: 0 0 6px; font-size: 2rem; }
.hero p { margin: 0; opacity: .92; font-size: 1.02rem; }
.chip { display: inline-block; padding: 3px 10px; margin: 2px 4px 2px 0; border-radius: 999px; background: #EEF2FF; color: #4338CA; font-size: .75rem; font-weight: 600; }
.chip.g { background: #ECFDF5; color: #047857; } .chip.o { background: #FFF7ED; color: #C2410C; }
.sub { color: #6B7280; font-size: .9rem; margin-top: -4px; }
.card-title { font-weight: 700; font-size: 1.05rem; color: #1E1B4B; margin: 0; }
div[data-testid="stPills"] button, div[data-testid="stSegmentedControl"] button { font-weight: 600; }
</style>
"""

def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)

def hero(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

def chips(items, cls=""):
    return "".join(f'<span class="chip {cls}">{i}</span>' for i in items)

def top_nav(options, default):
    """Top navigation bar (pills). Falls back to a horizontal radio on older Streamlit versions."""
    if "nav" not in st.session_state:
        st.session_state["nav"] = default
    if hasattr(st, "pills"):
        sel = st.pills("Navigation", options, selection_mode="single", key="nav", label_visibility="collapsed")
    else:
        sel = st.radio("Navigation", options, horizontal=True, key="nav", label_visibility="collapsed")
    if sel is None:
        sel = st.session_state.get("_last_nav", default)
    st.session_state["_last_nav"] = sel
    return sel

def go(page):
    """Button callback: jump to another page."""
    st.session_state["nav"] = page
