"""Look and feel only: design system (CSS), brand bar, navigation, KPI cards, styled charts. No business logic lives here."""
import html as _html
import altair as alt
import pandas as pd
import streamlit as st

BRAND, TAGLINE = "InsureLens", "Sri Lanka insurance intelligence"
PALETTE = ["#2563EB", "#0EA5A4", "#F59E0B", "#8B5CF6", "#EF4444", "#10B981", "#EC4899"]
LOGO = ('<svg width="30" height="30" viewBox="0 0 24 24" fill="none"><path d="M12 2l8 3v6c0 5-3.4 9.4-8 11-4.6-1.6-8-6-8-11V5l8-3z" fill="#2563EB"/>'
        '<path d="M8.5 12l2.3 2.3L15.8 9.5" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root { --navy:#0B1F3A; --blue:#2563EB; --teal:#0EA5A4; --bg:#F4F6FA; --card:#FFFFFF; --line:#E3E8F0; --text:#0F172A; --muted:#64748B; }
html, body, [class*="css"], .stMarkdown, button, input, textarea, select { font-family:'Inter',system-ui,sans-serif !important; }
.stApp { background: var(--bg); }
#MainMenu, footer { visibility:hidden; }
header[data-testid="stHeader"] { background:transparent; height:2.2rem; }
.block-container { padding-top:.6rem; padding-bottom:3rem; max-width:1320px; }
h1,h2,h3,h4 { color:var(--navy); letter-spacing:-.015em; font-weight:700; }
h3 { font-size:1.15rem; } p, li { color:#1E293B; }
a { color:var(--blue); text-decoration:none; } a:hover { text-decoration:underline; }

/* brand bar */
.brandbar { display:flex; align-items:center; justify-content:space-between; background:var(--navy); color:#fff; border-radius:16px; padding:12px 20px; margin:0 0 10px; box-shadow:0 6px 20px rgba(11,31,58,.18); }
.brandbar .l { display:flex; align-items:center; gap:12px; } .brandbar .t { font-weight:800; font-size:1.2rem; letter-spacing:-.02em; line-height:1.1; }
.brandbar .s { font-size:.76rem; opacity:.72; } .brandbar .r { display:flex; gap:8px; flex-wrap:wrap; justify-content:flex-end; }
.pill { display:inline-flex; align-items:center; gap:6px; padding:4px 11px; border-radius:999px; font-size:.74rem; font-weight:600; background:rgba(255,255,255,.12); color:#fff; border:1px solid rgba(255,255,255,.18); }
.dot { width:8px; height:8px; border-radius:50%; background:#34D399; display:inline-block; } .dot.off { background:#F59E0B; }

/* top navigation (st.pills) */
div[data-testid="stPills"] { background:#fff; border:1px solid var(--line); border-radius:14px; padding:6px; margin-bottom:14px; box-shadow:0 1px 3px rgba(15,23,42,.04); }
button[data-testid="stBaseButton-pills"], button[data-testid="stBaseButton-pillsActive"] { border-radius:10px !important; border:0 !important; font-weight:600; font-size:.86rem; padding:7px 14px; background:transparent; color:#475569; }
button[data-testid="stBaseButton-pills"]:hover { background:#EEF2FF; color:var(--blue); }
button[data-testid="stBaseButton-pillsActive"] { background:var(--navy) !important; color:#fff !important; box-shadow:0 4px 12px rgba(11,31,58,.25); }

/* sidebar */
[data-testid="stSidebar"] { background:var(--navy); }
[data-testid="stSidebar"] *:not(input):not(textarea):not(button):not(svg):not(path) { color:#E2E8F0; }
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3 { color:#fff; font-size:.8rem; text-transform:uppercase; letter-spacing:.08em; }
[data-testid="stSidebar"] .stButton button { background:var(--blue); color:#fff !important; border:0; font-weight:600; width:100%; }
[data-testid="stSidebar"] [data-baseweb="select"] * { color:#0F172A !important; }
.sb-brand { display:flex; align-items:center; gap:10px; padding:4px 0 10px; border-bottom:1px solid rgba(255,255,255,.12); margin-bottom:10px; }
.sb-brand b { color:#fff; font-size:1.05rem; } .sb-note { font-size:.72rem; opacity:.7; line-height:1.4; }

/* cards, kpis, headers */
.pagehead { display:flex; align-items:center; gap:14px; margin:2px 0 14px; }
.pagehead .ic { width:46px; height:46px; border-radius:14px; background:linear-gradient(135deg,#DBEAFE,#E0E7FF); display:flex; align-items:center; justify-content:center; font-size:1.4rem; }
.pagehead h1 { margin:0; font-size:1.55rem; } .pagehead p { margin:2px 0 0; color:var(--muted); font-size:.92rem; }
.hero { background:linear-gradient(115deg,#0B1F3A 0%,#1E3A8A 55%,#2563EB 100%); color:#fff; border-radius:20px; padding:30px 34px; margin:0 0 16px; box-shadow:0 14px 34px rgba(30,58,138,.28); position:relative; overflow:hidden; }
.hero:after { content:""; position:absolute; right:-60px; top:-60px; width:260px; height:260px; border-radius:50%; background:rgba(255,255,255,.07); }
.hero h1 { color:#fff; margin:0 0 6px; font-size:1.9rem; } .hero p { margin:0; color:#DBEAFE; font-size:1rem; max-width:760px; }
.kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(175px,1fr)); gap:12px; margin:6px 0 16px; }
.kpi { background:var(--card); border:1px solid var(--line); border-radius:16px; padding:14px 16px; display:flex; gap:12px; align-items:center; box-shadow:0 2px 8px rgba(15,23,42,.04); }
.kpi .ic { width:40px; height:40px; border-radius:12px; background:#EFF6FF; display:flex; align-items:center; justify-content:center; font-size:1.2rem; flex:none; }
.kpi .v { font-size:1.55rem; font-weight:800; color:var(--navy); line-height:1.1; } .kpi .l { font-size:.78rem; color:var(--muted); font-weight:600; } .kpi .d { font-size:.72rem; color:var(--teal); font-weight:600; }
.section { display:flex; align-items:baseline; gap:10px; margin:18px 0 6px; } .section:before { content:""; width:4px; height:18px; border-radius:2px; background:var(--blue); align-self:center; }
.section b { font-size:1.08rem; color:var(--navy); } .section span { color:var(--muted); font-size:.85rem; }
.empty { background:#fff; border:1.5px dashed #CBD5E1; border-radius:16px; padding:26px; text-align:center; color:var(--muted); }
.chip { display:inline-block; padding:3px 10px; margin:2px 4px 2px 0; border-radius:999px; background:#EFF6FF; color:#1D4ED8; font-size:.72rem; font-weight:600; }
.chip.g { background:#ECFDF5; color:#047857; } .chip.o { background:#FFF7ED; color:#C2410C; } .chip.r { background:#FEF2F2; color:#B91C1C; }
.sub { color:var(--muted); font-size:.88rem; } .card-title { font-weight:700; font-size:1.02rem; color:var(--navy); margin:0; }
.avatar { width:38px; height:38px; border-radius:12px; display:inline-flex; align-items:center; justify-content:center; color:#fff; font-weight:700; font-size:.9rem; margin-right:10px; vertical-align:middle; }
.disclaimer { background:#FFFBEB; border:1px solid #FDE68A; color:#92400E; border-radius:12px; padding:8px 12px; font-size:.78rem; }

/* streamlit widgets */
[data-testid="stMetric"] { background:#fff; border:1px solid var(--line); border-radius:16px; padding:12px 16px; box-shadow:0 2px 8px rgba(15,23,42,.04); }
[data-testid="stMetricValue"] { font-weight:800; color:var(--navy); }
.stButton button, .stDownloadButton button, .stLinkButton a { border-radius:10px; font-weight:600; transition:all .15s; }
.stButton button[kind="primary"], .stDownloadButton button[kind="primary"] { background:var(--blue); border:0; box-shadow:0 4px 12px rgba(37,99,235,.28); }
.stButton button:hover, .stDownloadButton button:hover { transform:translateY(-1px); box-shadow:0 6px 16px rgba(37,99,235,.22); }
[data-testid="stDataFrame"], [data-testid="stDataEditor"] { border-radius:14px; overflow:hidden; border:1px solid var(--line); box-shadow:0 1px 4px rgba(15,23,42,.04); }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius:16px; }
div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] { background:#fff; border:1px solid var(--line) !important; box-shadow:0 2px 8px rgba(15,23,42,.04); }
[data-testid="stChatMessage"] { background:#fff; border:1px solid var(--line); border-radius:16px; box-shadow:0 2px 8px rgba(15,23,42,.04); }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { background:#EFF6FF; border-color:#BFDBFE; }
[data-testid="stChatInput"] { border-radius:14px; }
[data-testid="stExpander"] { background:#fff; border-radius:14px; border:1px solid var(--line); }
.stTabs [data-baseweb="tab-list"] { gap:4px; border-bottom:1px solid var(--line); }
.stTabs [data-baseweb="tab"] { padding:8px 16px; font-weight:600; color:#475569; }
.stTabs [aria-selected="true"] { color:var(--blue); }
[data-testid="stForm"] { background:#fff; border-radius:16px; border:1px solid var(--line); padding:18px; box-shadow:0 2px 8px rgba(15,23,42,.04); }
[data-testid="stAlert"] { border-radius:12px; }
/* news cards */
.ngrid { display:grid; grid-template-columns:repeat(auto-fill,minmax(250px,1fr)); gap:20px; margin:8px 0 18px; align-items:start; }
.ncard { display:block; background:linear-gradient(180deg,#FFFFFF 0%,#E6EFFF 100%); border:1px solid #D6E2F8; border-radius:22px; padding:10px 10px 16px; text-decoration:none !important; color:inherit !important; box-shadow:0 8px 22px rgba(30,58,138,.10); transition:transform .18s ease, box-shadow .18s ease; }
.ncard:hover { transform:translateY(-5px); box-shadow:0 16px 32px rgba(30,58,138,.20); text-decoration:none !important; }
.nimg { height:152px; border-radius:15px; overflow:hidden; background:linear-gradient(135deg,#2563EB,#8B5CF6); display:flex; align-items:center; justify-content:center; color:rgba(255,255,255,.9); font-weight:800; font-size:2.2rem; }
.nimg img { width:100%; height:100%; object-fit:cover; display:block; }
.nbody { padding:12px 10px 0; } .nmeta { font-size:.78rem; color:#475569; font-weight:500; margin-bottom:3px; }
.ntitle { font-weight:800; color:#0B1F3A; font-size:1.02rem; line-height:1.32; margin:10px 0 8px; display:-webkit-box; -webkit-line-clamp:4; -webkit-box-orient:vertical; overflow:hidden; }
.nins { font-size:.78rem; color:#2563EB; font-weight:700; }
</style>
"""

def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)

def brand_bar(loaded=None, detail=""):
    on = '<span class="dot"></span> Data loaded' if loaded else '<span class="dot off"></span> No data loaded'
    extra = f'<span class="pill">{detail}</span>' if detail else ""
    st.markdown(f'<div class="brandbar"><div class="l">{LOGO}<div><div class="t">{BRAND}</div><div class="s">{TAGLINE}</div></div></div>'
                f'<div class="r"><span class="pill">{on}</span>{extra}<span class="pill">IRCSL-registered insurers</span></div></div>', unsafe_allow_html=True)

def sidebar_brand():
    st.markdown(f'<div class="sb-brand">{LOGO}<b>{BRAND}</b></div>', unsafe_allow_html=True)

def sidebar_note():
    st.markdown('<p class="sb-note">Indicative information only. Not insurance advice or an offer of cover. Confirm everything with a licensed broker.</p>', unsafe_allow_html=True)

def hero(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

def page_header(icon, title, subtitle=""):
    st.markdown(f'<div class="pagehead"><div class="ic">{icon}</div><div><h1>{title}</h1><p>{subtitle}</p></div></div>', unsafe_allow_html=True)

def section(title, sub=""):
    st.markdown(f'<div class="section"><b>{title}</b><span>{sub}</span></div>', unsafe_allow_html=True)

def kpis(items):
    """items: (icon, label, value[, detail])"""
    html = "".join(f'<div class="kpi"><div class="ic">{i[0]}</div><div><div class="v">{i[2]}</div><div class="l">{i[1]}</div>'
                   + (f'<div class="d">{i[3]}</div>' if len(i) > 3 and i[3] else "") + "</div></div>" for i in items)
    st.markdown(f'<div class="kpis">{html}</div>', unsafe_allow_html=True)

def empty(msg, icon="📭"):
    st.markdown(f'<div class="empty"><div style="font-size:1.8rem">{icon}</div>{msg}</div>', unsafe_allow_html=True)

def chips(items, cls=""):
    return "".join(f'<span class="chip {cls}">{i}</span>' for i in items if i != "")

def avatar(name):
    colors = ["#2563EB", "#0EA5A4", "#8B5CF6", "#F59E0B", "#EF4444", "#10B981", "#EC4899", "#0891B2"]
    initials = "".join(w[0] for w in name.replace("(", " ").split()[:2]).upper() or "?"
    return f'<span class="avatar" style="background:{colors[sum(map(ord, name)) % len(colors)]}">{initials}</span>'

STATUS = {"Within published limits": "🟢 Within published limits", "Outside published limits": "🔴 Outside published limits", "Limits not published": "⚪ Limits not published"}

# ---------------- charts ----------------
def _long(data):
    if isinstance(data, pd.Series):
        d = data.rename("value").to_frame(); d.index.name = "label"; d = d.reset_index(); d["series"] = "Value"; return d[["label", "series", "value"]]
    d = data.copy(); d.index.name = "label"
    return d.reset_index().melt("label", var_name="series", value_name="value")

def _show(chart, into):
    chart = chart.configure_view(strokeWidth=0).configure_axis(gridColor="#EEF1F6", domain=False, tickSize=0, labelColor="#475569", labelFontSize=11).configure_legend(labelColor="#475569")
    tgt = into or st
    try:
        tgt.altair_chart(chart, width="stretch")
    except TypeError:
        tgt.altair_chart(chart, use_container_width=True)

def bar(data, into=None, horizontal=None):
    d = _long(data)
    if d.empty:
        return (into or st).caption("No data to chart yet.")
    d["label"] = d["label"].astype(str); n = d["label"].nunique(); horiz = (n > 5) if horizontal is None else horizontal
    multi = d["series"].nunique() > 1
    color = alt.Color("series:N", scale=alt.Scale(range=PALETTE), legend=alt.Legend(title=None, orient="bottom")) if multi else alt.value(PALETTE[0])
    tip = [alt.Tooltip("label:N", title="Name"), alt.Tooltip("series:N", title="Series"), alt.Tooltip("value:Q", title="Value", format=",.2f")]
    base = alt.Chart(d).mark_bar(cornerRadiusEnd=5, size=18 if horiz else 28)
    if horiz:
        ch = base.encode(y=alt.Y("label:N", sort=None, title=None, axis=alt.Axis(labelLimit=240)), x=alt.X("sum(value):Q", title=None), color=color, tooltip=tip).properties(height=max(160, 30 * n))
    else:
        ch = base.encode(x=alt.X("label:N", sort=None, title=None, axis=alt.Axis(labelAngle=-25, labelLimit=150)), y=alt.Y("sum(value):Q", title=None), color=color, tooltip=tip).properties(height=260)
    _show(ch, into)

def line(data, into=None):
    d = _long(data)
    if d.empty:
        return (into or st).caption("No data to chart yet.")
    d["label"] = d["label"].astype(str)
    ch = alt.Chart(d).mark_line(point=True, strokeWidth=3, color=PALETTE[0]).encode(x=alt.X("label:N", sort=None, title=None), y=alt.Y("sum(value):Q", title=None),
                                                                                    tooltip=["label", "value"]).properties(height=240)
    _show(ch, into)

# ---------------- navigation ----------------
def top_nav(options, default):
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
    st.session_state["nav"] = page


# ---------------- news cards ----------------
def _fmt_date(d):
    try:
        t = pd.to_datetime(d, errors="coerce")
        return "" if pd.isna(t) else t.strftime("%B %d, %Y")
    except Exception:
        return ""

def news_grid(cards, empty_msg="Nothing to show yet."):
    """Card grid like a news section: image, date, category, headline, insurer. cards: dicts with title,url,image,date,category,insurer."""
    if not cards:
        return empty(empty_msg)
    esc = lambda x: _html.escape(str(x or ""), quote=True)
    out = []
    for c in cards:
        url = str(c.get("url") or "#"); url = url if url.startswith("http") else "#"
        img = str(c.get("image") or ""); name = str(c.get("insurer") or "")
        inner = (f'<img src="{esc(img)}" alt="" loading="lazy" referrerpolicy="no-referrer">' if img.startswith("http")
                 else "".join(w[0] for w in name.replace("(", " ").split()[:2]).upper() or "📰")
        d = _fmt_date(c.get("date")); cat = c.get("category") or c.get("platform") or "News"
        out.append(f'<a class="ncard" href="{esc(url)}" target="_blank" rel="noopener noreferrer"><div class="nimg">{inner}</div><div class="nbody">'
                   + (f'<div class="nmeta">📅 {esc(d)}</div>' if d else "") + f'<div class="nmeta">🏷️ {esc(cat)}</div>'
                   f'<div class="ntitle">{esc(c.get("title"))}</div><div class="nins">{esc(name)} · Read more →</div></div></a>')
    st.markdown('<div class="ngrid">' + "".join(out) + "</div>", unsafe_allow_html=True)
