"""Extra dashboard pages (read-only views over data the app already loads): Home, Insurers, Policy Library, Underwriting Terms, News & Posts, About."""
import json, os
import pandas as pd
import streamlit as st
import yaml
import ui
from explorer import chunk_table, ALL
from facts import load_facts
from quote import EXPECTED, LABEL
from uwspec import SPECS

NAV = ["🏠 Home", "💬 Chatbot", "📈 Market Explorer", "🧮 Underwrite & Quote", "🏢 Insurers", "📚 Policy Library", "🔍 Underwriting Terms", "📣 News & Posts", "ℹ️ About"]
PRODUCT_KINDS = ["web", "manual", "policydoc"]

def _json(path, default):
    try:
        return json.load(open(path))
    except Exception:
        return default

def collect_cards(df):
    """News/blog cards found by the crawler plus social posts (CSV / Facebook / YouTube). Newest first."""
    cards = list(_json("index/news_cards.json", []))
    for _, r in df[df.kind == "social"].drop_duplicates("source").iterrows():
        cards.append({"insurer": r.insurer, "title": " ".join(r.text.split())[:110], "url": r.source, "image": r.get("image", "") or "", "date": r.date,
                      "category": (r.platform or "Social").title(), "platform": r.platform})
    if not cards:  # older index without cards: fall back to the news page text
        for _, r in df[df.kind == "news"].drop_duplicates("source").iterrows():
            cards.append({"insurer": r.insurer, "title": r.title or " ".join(r.text.split())[:100], "url": r.source, "image": "", "date": "", "category": "News", "platform": "website"})
    uniq = list({c["url"]: c for c in cards if c.get("url")}.values())
    return sorted(uniq, key=lambda c: c.get("date") or "0000", reverse=True)

def onboarding():
    ui.hero("Insurance Broking Intelligence Dashboard", "A broker's workbench to compare products, underwriting terms, posts and quotations across IRCSL-registered insurers.")
    st.info("👋 **Welcome!** No content is loaded yet.")
    st.markdown("**Get started in 3 steps**\n1. Open the sidebar (top-left arrow).\n2. Tick *Include policy PDFs* (recommended) and press **Load / refresh content from insurer URLs**.\n3. Wait a few minutes, then explore the tabs above.")

def home(vs, ver, names):
    df = chunk_table(vs, ver, tuple(names)); F = load_facts(names)
    web = df[df.kind.isin(PRODUCT_KINDS) | (df.platform == "manual")]; posts = df[df.kind.isin(["social", "news"])]
    ui.hero("Insurance Broking Intelligence Dashboard", "A broker's workbench to compare products, underwriting terms, posts and quotations across IRCSL-registered insurers - in one place.")
    ui.kpis([("🏢", "Insurers tracked", len(names)), ("📄", "Pages & documents", int(df.source.nunique())), ("📑", "Policy PDFs", int(df[df.kind == "policydoc"].source.nunique())),
             ("🔍", "Underwriting facts", len(F), f"{int((F.origin == 'Verified from source').sum())} verified"), ("📣", "Posts / news", int(posts.source.nunique())),
             ("🗂️", "Categories covered", int(sum(bool(web[k].any()) for k in ALL)))])
    a, b = st.columns(2)
    with a:
        ui.section("Content per insurer", "distinct pages and documents loaded")
        ui.bar(df.groupby("insurer").source.nunique().sort_values(ascending=False), into=st)
    with b:
        ui.section("Insurers per category", "companies with content about each category")
        ui.bar(pd.Series({k: int(web[web[k]].insurer.nunique()) for k in ALL}).sort_values(ascending=False))
    ui.section("Where to next?", "jump straight into a tool")
    cards = [("💬 Chatbot", "Describe what you need and get a best pick, comparison table, charts and posts."),
             ("📈 Market Explorer", "Every general and life category: companies, policies, posts, figures, comparisons."),
             ("🧮 Underwrite & Quote", "Apply each insurer's own underwriting terms, compare premiums, download a PDF quotation.")]
    for col, (t, d) in zip(st.columns(3), cards):
        with col.container(border=True):
            st.markdown(f'<p class="card-title">{t}</p><p class="sub">{d}</p>', unsafe_allow_html=True)
            st.button("Open", key="go_" + t, on_click=ui.go, args=(t,), use_container_width=False)
    ui.section("Latest news & posts", "fresh from the insurers")
    ui.news_grid(collect_cards(df)[:8], "No news or posts found yet. Reload content, or add posts in data/social/*.csv.")
    st.button("See all news & posts →", on_click=ui.go, args=("📣 News & Posts",))
    try:
        import datetime
        st.caption("Content last loaded: " + datetime.datetime.fromtimestamp(ver).strftime("%d %b %Y %H:%M"))
    except Exception:
        pass

def insurers_view(vs, ver, names):
    df = chunk_table(vs, ver, tuple(names)); F = load_facts(names)
    cfg = yaml.safe_load(open("insurers.yaml"))["insurers"]; soc = {s["insurer"]: s for s in _json("index/social_links.json", [])}
    web = df[df.kind.isin(PRODUCT_KINDS) | (df.platform == "manual")]
    ui.page_header("🏢", "Insurer Directory", "Profiles of every insurer: website, social pages, content loaded, underwriting terms found and categories covered.")
    q, t = st.columns([2, 1]); text = q.text_input("Search", placeholder="e.g. Ceylinco, takaful, life..."); typ = t.multiselect("Type", sorted({i.get("type", "") for i in cfg}))
    items = [i for i in cfg if (not text or text.lower() in i["name"].lower()) and (not typ or i.get("type") in typ)]
    st.caption(f"{len(items)} insurers")
    for row in range(0, len(items), 3):
        for col, ins in zip(st.columns(3), items[row: row + 3]):
            n = ins["name"]; d = df[df.insurer == n]; w = web[web.insurer == n]; f = F[F.insurer == n]
            tags = [k for k, _ in sorted(((k, int(w[k].sum())) for k in ALL), key=lambda x: -x[1]) if w[k].sum() > 0][:4]
            s = soc.get(n, {}); links = " · ".join(f"[{k}]({v})" for k, v in s.items() if k != "insurer")
            with col.container(border=True):
                st.markdown(ui.avatar(n) + f'<span class="card-title">{n}</span><br>' + ui.chips([ins.get("type", "")]) + ui.chips([f"{int(d.source.nunique())} pages/docs", f"{int((d.kind == 'policydoc').groupby(d.source).any().sum())} PDFs"], "g")
                            + ui.chips([f"{len(f)} underwriting facts"], "o"), unsafe_allow_html=True)
                st.markdown(f"[🌐 Website]({ins['url']})" + (f" · {links}" if links else ""))
                st.markdown(ui.chips(tags) if tags else '<span class="sub">No category content loaded yet</span>', unsafe_allow_html=True)

def library_view(vs, ver, names):
    df = chunk_table(vs, ver, tuple(names))
    ui.page_header("📚", "Policy Library", "Every page, brochure and policy document loaded, with links to the original source.")
    docs = df[df.kind.isin(PRODUCT_KINDS) | (df.platform == "manual")].drop_duplicates("source")
    a, b, c = st.columns([2, 2, 2])
    ins = a.multiselect("Insurer", sorted(docs.insurer.unique())); kind = b.multiselect("Type", ["web", "policydoc", "manual"]); kw = c.text_input("Keyword in content")
    if ins: docs = docs[docs.insurer.isin(ins)]
    if kind: docs = docs[docs.kind.isin(kind) | docs.platform.isin(kind)]
    if kw: docs = docs[docs.text.str.contains(kw, case=False, regex=False)]
    out = docs.assign(Type=docs.kind.map({"policydoc": "Policy document (PDF)", "web": "Web page", "manual": "Manual file"}).fillna("Web page"))[["insurer", "Type", "title", "source"]].rename(columns={"insurer": "Insurer", "title": "Title", "source": "Link"})
    st.caption(f"{len(out)} documents")
    st.dataframe(out, hide_index=True, column_config={"Link": st.column_config.LinkColumn("Link", display_text="open")})
    st.download_button("Download list (CSV)", out.to_csv(index=False).encode(), "policy_library.csv", "text/csv")

def terms_view(vs, ver, names):
    F = load_facts(names)
    ui.page_header("🔍", "Underwriting Terms", "What each insurer publishes about excess, no-claim bonus, age limits, waiting periods and loadings - each with its source.")
    if F.empty:
        ui.empty("No underwriting terms yet.<br>Reload content with <b>Include policy PDFs</b> ticked.", "🔍"); return
    a, b = st.columns(2)
    cats = a.multiselect("Category", sorted(F.category.unique())); ins = b.multiselect("Insurer", sorted(F.insurer.unique()))
    mask = pd.Series(True, index=F.index)
    if cats: mask &= F.category.isin(cats)
    if ins: mask &= F.insurer.isin(ins)
    G = F[mask]
    ui.kpis([("📋", "Facts", len(G)), ("✅", "Verified from source", int((G.origin == "Verified from source").sum())), ("🏢", "Insurers covered", int(G.insurer.nunique()))])
    t1, t2, t3 = st.tabs(["Facts table", "Coverage matrix", "Chart"])
    with t1:
        tab = G.assign(Term=G.topic.map(lambda t: LABEL.get(t, t)), Value=G.value.astype(str))[["insurer", "category", "Term", "Value", "origin", "source", "snippet"]].rename(columns={"insurer": "Insurer", "category": "Category", "origin": "Status", "source": "Source", "snippet": "Evidence"})
        st.dataframe(tab, hide_index=True, column_config={"Source": st.column_config.LinkColumn("Source", display_text="open")})
        st.download_button("Download facts (CSV)", tab.to_csv(index=False).encode(), "underwriting_terms.csv", "text/csv")
    with t2:
        cat = st.selectbox("Insurance type", list(SPECS), key="terms_cat")
        topics = EXPECTED.get(cat, ["min_premium_rs", "survey_required_above"]); rows = []
        for n in names:
            r = {"Insurer": n}
            for tp in topics:
                m = F[(F.insurer == n) & (F.topic == tp) & (F.category.isin(SPECS[cat]["fc"] + ["General"]))]
                r[LABEL[tp]] = str(m.iloc[0].value) if len(m) else "n/p"
            rows.append(r)
        st.dataframe(pd.DataFrame(rows), hide_index=True); st.caption("n/p = not published (or not found). Ask the insurer.")
    with t3:
        ui.bar(G.groupby(["insurer", "origin"]).size().unstack(fill_value=0), into=st)

def _more():
    st.session_state["news_n"] = st.session_state.get("news_n", 12) + 12

def news_view(vs, ver, names):
    df = chunk_table(vs, ver, tuple(names)); cards = collect_cards(df)
    ui.page_header("📣", "News & Posts", "Latest announcements, promotions and social posts from the insurers.")
    if not cards:
        ui.empty("No news or posts loaded yet.<br>Reload content, or add posts in <code>data/social/*.csv</code>, or set FB_ACCESS_TOKEN / YOUTUBE_API_KEY.")
        return
    a, b, c = st.columns(3)
    ins = a.multiselect("Insurer", sorted({x["insurer"] for x in cards})); cat = b.multiselect("Category", sorted({x.get("category", "News") for x in cards}))
    src = c.multiselect("Source", sorted({x.get("platform", "website") for x in cards}))
    if ins: cards = [x for x in cards if x["insurer"] in ins]
    if cat: cards = [x for x in cards if x.get("category", "News") in cat]
    if src: cards = [x for x in cards if x.get("platform", "website") in src]
    n = st.session_state.get("news_n", 12)
    st.caption(f"{len(cards)} items")
    ui.news_grid(cards[:n], "Nothing matches these filters.")
    if len(cards) > n:
        st.button("Load more", on_click=_more)
    if cards:
        with st.expander("📊 Insights"):
            cdf = pd.DataFrame(cards); i1, i2 = st.columns(2)
            i1.markdown("**Items per insurer**"); ui.bar(cdf.groupby("insurer").size().sort_values(ascending=False), into=i1)
            dt = pd.to_datetime(cdf.date, errors="coerce").dropna()
            if len(dt):
                i2.markdown("**Items per month**"); ui.line(dt.dt.to_period("M").astype(str).value_counts().sort_index(), into=i2)

def about_view():
    ui.page_header("ℹ️", "About this dashboard", "How it works, what it can and cannot tell you.")
    st.markdown("""
**What it does**
- Loads public content from the websites (and policy documents) of the insurers registered with IRCSL.
- Chatbot suggests a best product with a comparison table, charts and related posts.
- Market Explorer analyses every general and life category.
- Underwrite & Quote applies each insurer's own published underwriting terms and compares quotations.

**Where the data comes from**
- Insurer websites, news pages and policy PDFs (robots.txt respected); manual files in `data/manual`; posts you add in `data/social`; official APIs where you provide keys.
- Underwriting terms: verified by hand (`data/underwriting_rules.yaml`) or auto-extracted from policy documents. Auto-extracted items are marked *verify*.

**Limits you should know**
- Exact premiums are not published. Quotes are only as real as the figures you enter.
- Keyword matching can miss or mis-read details. Always check the source link.
- Facebook / LinkedIn are not scraped (terms of service); use the CSV import or official APIs.
- Free AI services may be unreliable; do not type personal identifiers into any AI chat.

**Disclaimer**: indicative information from a student prototype, not insurance advice or an offer of cover. Confirm everything with a licensed insurance broker.

**Built with** Streamlit · LangChain · FAISS · sentence-transformers · pandas · ReportLab · free LLM options (local Ollama, keyless pool, Groq, Gemini).
""")
