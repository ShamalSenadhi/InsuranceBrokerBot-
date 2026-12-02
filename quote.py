"""Underwrite & Quote. Underwriting differs by insurer, so this view uses each insurer's OWN published terms (policy documents, IPIDs,
brochures) gathered into data/underwriting_rules.yaml and index/facts.json. Insurers do not publish exact premiums: premiums come from
REAL quotes you enter, or are clearly-marked placeholder estimates. Customer details stay in this session; no AI model sees them."""
import hashlib, io, json, os, re
from datetime import date
import pandas as pd
import streamlit as st
import ui
from explorer import chunk_table, FEATS, GENERIC, FIG, lkr, fmt, same
from facts import load_facts, getv
from uwspec import SPECS, CATS_BY_GROUP

CATCFG = SPECS
EXPECTED = {"Motor": ["ncb_max_pct", "excess_by_vehicle_age", "max_driver_age"], "Health (individual / family)": ["max_entry_age", "waiting_days", "loading_over_age", "copay_pct"],
            "Travel": ["max_age"], "Personal Accident": ["max_entry_age"], "Group Life & Health (corporate)": ["max_entry_age", "min_premium_rs"]}
for _c in ("Life - Term", "Life - Endowment / Savings", "Life - Investment-linked", "Life - Pension / Retirement", "Life - Child Education", "Critical Illness"):
    EXPECTED[_c] = ["max_entry_age", "min_sum_assured", "max_term", "free_look_days"]
LABEL = {"ncb_max_pct": "Max no-claim bonus", "excess_by_vehicle_age": "Excess by vehicle age", "max_driver_age": "Driver age limit", "max_entry_age": "Maximum entry age",
         "waiting_days": "Waiting period", "loading_over_age": "Age loading", "medical_above_sa": "Medical exam threshold", "max_age": "Maximum age", "min_premium_rs": "Minimum premium",
         "excess_hire": "Hire excess", "excess_rental": "Rental excess", "excess_motorcycle": "Motorcycle excess", "young_driver_age": "Young driver age", "young_driver_excess": "Young driver excess",
         "tppd_limit": "Third-party property limit", "copay_pct": "Co-payment %", "min_entry_age": "Minimum entry age", "ncb_pct_per_year": "NCB per year", "max_age_maturity": "Max age at maturity",
         "min_sum_assured": "Minimum sum assured", "max_sum_assured": "Maximum sum assured", "min_term": "Minimum term (yrs)", "max_term": "Maximum term (yrs)", "free_look_days": "Free-look days",
         "grace_days": "Grace period (days)", "survey_required_above": "Survey required above (Rs)"}

# ---------------- form ----------------
def render_form(cat):
    spec = SPECS[cat]["spec"]; groups = list(dict.fromkeys(f["g"] for f in spec)); p = {}
    tabs = st.tabs(groups) if len(groups) > 1 else [st.container()]
    for tab, g in zip(tabs, groups):
        with tab:
            cols = st.columns(2); i = 0
            for f in [x for x in spec if x["g"] == g]:
                key = f"f_{cat}_{f['k']}"
                if f["t"] == "m":
                    p[f["k"]] = st.multiselect(f["l"], f["o"], key=key); continue
                tgt = cols[i % 2]; i += 1
                if f["t"] == "s":
                    p[f["k"]] = tgt.selectbox(f["l"], f["o"], index=f["o"].index(f["d"]) if f.get("d") in f["o"] else 0, key=key)
                elif f["t"] == "n":
                    p[f["k"]] = tgt.number_input(f["l"], min_value=f["lo"], max_value=f["hi"], value=f["d"], step=f["step"], key=key)
                else:
                    p[f["k"]] = tgt.text_input(f["l"], key=key)
    return p

# ---------------- risk indicators (general, not insurer rules) ----------------
ICON = {"high": "🔴", "med": "🟠", "ok": "🟢", "info": "🔵"}
CHIP = {"high": "r", "med": "o", "ok": "g", "info": ""}

def risk_profile(cat, p):
    ind = SPECS[cat]["ind"](p)
    high = sum(i[0] == "high" for i in ind); med = sum(i[0] == "med" for i in ind)
    band = "High - expect referral and special terms" if high >= 2 else "Elevated - some items need underwriter review" if high == 1 or med >= 3 else "Standard - few risk flags"
    return ind, band

# ---------------- per-insurer assessment ----------------
def assess(ins, cat, p, F):
    """Apply THIS insurer's published terms to the customer. Nothing is assumed: missing terms are listed as gaps."""
    cfg = SPECS[cat]; G = lambda t: getv(F, ins, cfg["fc"], t)
    r = dict(parts=[], loading=0.0, ncb_cap=G("ncb_max_pct"), notes=[]); ok, bad = [], []
    def chk(val, lim, label, upper=True):
        if lim is None: return
        (ok if (val <= lim if upper else val >= lim) else bad).append(f"{label} {val:,.0f} vs published {'limit' if upper else 'minimum'} {lim:,.0f}")
    age = cfg["age"](p) if cfg["age"] else None; term = cfg["term"](p) if cfg["term"] else None; b = cfg["basis"](p)
    if age is not None:
        chk(age, G("max_entry_age"), "age"); chk(age, G("max_age"), "age"); chk(age, G("min_entry_age"), "age", False)
        if term and G("max_age_maturity"): chk(age + term, G("max_age_maturity"), "age at maturity")
    if term: chk(term, G("max_term"), "term"); chk(term, G("min_term"), "term", False)
    if b: chk(b, G("max_sum_assured"), "sum assured/insured"); chk(b, G("min_sum_assured"), "sum assured/insured", False)
    if G("survey_required_above") and b >= G("survey_required_above"): r["notes"].append(f"Survey / valuation required (value Rs {b:,.0f} is at/above Rs {G('survey_required_above'):,.0f})")
    if G("medical_above_sa") and cat.startswith(("Life", "Critical")) and b >= G("medical_above_sa"): r["notes"].append(f"Medical exam required (Rs {b:,.0f} is at/above Rs {G('medical_above_sa'):,.0f})")
    for t, lab in (("free_look_days", "Free-look period {} days"), ("grace_days", "Grace period {} days")):
        if G(t): r["notes"].append(lab.format(int(G(t))))
    if cat == "Motor":
        vage = date.today().year - p["year"]; ex = G("excess_by_vehicle_age")
        if ex:
            amt = max([rs for a, rs in ex if vage >= a], default=0)
            if amt: r["parts"].append((f"Vehicle {vage} years old", amt))
        if p["vtype"] == "Motorcycle" and G("excess_motorcycle"): r["parts"].append(("Motorcycle", G("excess_motorcycle")))
        if p["usage"].startswith("Hire") and G("excess_hire"): r["parts"].append(("Hire use", G("excess_hire")))
        if p["usage"].startswith("Rental") and G("excess_rental"): r["parts"].append(("Rental use", G("excess_rental")))
        yd, ye = G("young_driver_age"), G("young_driver_excess")
        if yd and ye and p["dage"] < yd: r["parts"].append((f"Driver under {yd}", ye))
        md = G("max_driver_age")
        if md is not None: (ok if p["dage"] < md else bad).append(f"driver age {p['dage']} vs published limit below {md}")
        if G("tppd_limit"): r["notes"].append(f"Third-party property limit Rs {G('tppd_limit'):,.0f}")
    if cfg["ex"] == "Health & Medical" and age is not None:
        lo = G("loading_over_age")
        if lo and age >= lo[0]: r["loading"] = float(lo[1]); r["notes"].append(f"Published age loading {lo[1]}% (age {lo[0]}+)")
        if G("waiting_days"): r["notes"].append(f"Waiting period {int(G('waiting_days'))} days")
        if G("copay_pct"): r["notes"].append(f"Co-payment {G('copay_pct')}%")
    r["excess"] = sum(v for _, v in r["parts"])
    r["status"] = "Outside published limits" if bad else "Within published limits" if ok else "Limits not published"
    r["checks"] = ok + bad
    r["gaps"] = [LABEL[t] for t in EXPECTED.get(cat, ["min_premium_rs", "survey_required_above"]) if G(t) is None]
    return r

def premium(cat, p, A, row, rate_col, levy):
    cfg = SPECS[cat]; quoted = float(row["Quoted premium (Rs/yr)"] or 0)
    if quoted > 0:
        return dict(base=quoted, loading=0, addons=0, ncb=0, min_applied=False, levies=0, total=quoted, real=True)
    rate = float(row[rate_col])
    base = rate * p.get("days", 1) * p.get("travellers", 1) if cfg["mode"] == "per_day" else rate / 100 * cfg["basis"](p)
    loaded = base * (1 + (float(row["Risk loading % (as quoted)"]) + A["loading"]) / 100)
    addons = base * float(row["Add-ons %"]) / 100
    ncb_pct = (min(p.get("ncb", 0), A["ncb_cap"]) if A["ncb_cap"] is not None else p.get("ncb", 0)) if cat == "Motor" else 0
    ncb = ncb_pct / 100 * loaded
    raw = loaded + addons - ncb; sub = max(raw, float(row["Min premium (Rs)"])); lv = sub * levy / 100
    return dict(base=base, loading=loaded - base, addons=addons, ncb=-ncb, min_applied=sub > raw, levies=lv, total=sub + lv, real=False)

# ---------------- PDF ----------------
def make_pdf(cat, p, ins, A, q, name, levy, basis_note, sources, band=""):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
    st_ = getSampleStyleSheet(); buf = io.BytesIO()
    ref = "QT-" + date.today().strftime("%Y%m%d") + "-" + hashlib.md5(f"{cat}{p}{ins}".encode()).hexdigest()[:5].upper()
    d = SimpleDocTemplate(buf, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40)
    def tb(rows, w):
        t = Table([[Paragraph(str(c).replace("&", "&amp;").replace("<", "&lt;"), st_["BodyText"]) for c in r] for r in rows], colWidths=w)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke), ("VALIGN", (0, 0), (-1, -1), "TOP")])); return t
    labels = {f["k"]: f["l"] for f in SPECS[cat]["spec"]}
    inputs = [[labels.get(k, k), ", ".join(v) if isinstance(v, list) else str(v)] for k, v in p.items() if v not in ("", None, [])]
    pb = [["Item", "Amount (Rs)"], ["Premium (quoted / base)", f"{q['base']:,.0f}"]]
    if not q["real"]:
        pb += [["Risk loading", f"{q['loading']:,.0f}"], ["Add-ons", f"{q['addons']:,.0f}"], ["No-claim discount", f"{q['ncb']:,.0f}"], [f"Taxes / levies ({levy}%)", f"{q['levies']:,.0f}"]]
    pb += [["TOTAL ANNUAL PREMIUM", f"{q['total']:,.0f}"]]
    terms = [["Eligibility", A["status"] + ("; " + "; ".join(A["checks"]) if A["checks"] else "")],
             ["Excess", (f"Rs {A['excess']:,.0f} (" + "; ".join(f"{a}: Rs {b:,.0f}" for a, b in A["parts"]) + ")") if A["parts"] else "Not published / none found"],
             ["Max no-claim bonus", f"{A['ncb_cap']}%" if A["ncb_cap"] is not None else "Not published"], ["Other published terms", "; ".join(A["notes"]) or "-"],
             ["Not published (ask insurer)", ", ".join(A["gaps"]) or "-"]]
    story = [Paragraph("Indicative Quotation", st_["Title"]), Paragraph(f"Ref: {ref} &nbsp; Date: {date.today():%d %B %Y}", st_["Normal"]), Spacer(1, 8),
             Paragraph(f"<b>Prepared for:</b> {name or 'Customer'} &nbsp; <b>Insurer:</b> {ins} &nbsp; <b>Class:</b> {cat}", st_["Normal"]), Spacer(1, 8),
             Paragraph("Customer details", st_["Heading3"]), tb(inputs, [190, 320]), Spacer(1, 8)]
    if band: story += [Paragraph("General risk profile: " + band, st_["Normal"]), Spacer(1, 6)]
    story += [Paragraph(f"{ins}: published underwriting terms applied", st_["Heading3"]), tb(terms, [150, 360]), Spacer(1, 8),
              Paragraph("Premium", st_["Heading3"]), tb(pb, [330, 180]), Spacer(1, 6), Paragraph(f"Premium basis: {basis_note}", st_["Italic"]), Spacer(1, 6),
              Paragraph(("Sources of terms: " + "; ".join(sources[:5])) if sources else "Sources: none published.", st_["Italic"]), Spacer(1, 6),
              Paragraph("This is an indicative estimate from a student prototype dashboard. It is NOT an offer, quotation or contract of insurance. The final premium, terms and acceptance are decided by the insurer after its own underwriting. Confirm everything with a licensed insurance broker.", st_["Italic"])]
    d.build(story); return buf.getvalue()

# ---------------- view ----------------
def rates_for(cat, cfg, p, offering, names, real, F):
    rows = []; tp = cat == "Motor" and p.get("cover", "").startswith("Third")
    for n in names:
        r = next((x for x in real if x["category"] == cat and same(x["insurer"], n)), None)
        mp = getv(F, n, cfg["fc"], "min_premium_rs")
        rows.append({"Include": bool(r) or n in offering, "Insurer": n,
                     f"Rate ({cfg['unit']})": float(r["rate"]) if r and str(r["rate"]).strip() else (1.0 if tp else cfg["base"]),
                     "Min premium (Rs)": float(r["min_premium"]) if r and str(r.get("min_premium", "")).strip() else float(mp or cfg["minp"]),
                     "Risk loading % (as quoted)": 0.0, "Add-ons %": 0.0,
                     "Quoted premium (Rs/yr)": float(r["quoted_premium"]) if r and str(r.get("quoted_premium", "")).strip() else 0.0,
                     "Basis of figure": (r["source"] or "Real figure (data/rates.csv)") if r else "ASSUMPTION - replace with a real quote"})
    return pd.DataFrame(rows)

def quote_view(vs, ver, names):
    ui.page_header("🧮", "Underwrite & Quote", "Underwriting differs by company, so every check uses that insurer's own published terms (policy documents, IPIDs, brochures, each with its source). Exact premiums are not published: use real quotes in step 6. Customer details stay in this session; no AI model sees them.")
    df = chunk_table(vs, ver, tuple(names)); F = load_facts(names)
    web = df[df.kind.isin(["web", "manual", "policydoc"]) | (df.platform == "manual")]
    c1, c2 = st.columns([1, 2])
    grp = c1.radio("1. Class of business", list(CATS_BY_GROUP), horizontal=True)
    cat = c2.selectbox("Insurance type", CATS_BY_GROUP[grp]); cfg = SPECS[cat]
    with st.form("uw_" + cat):
        st.markdown("**2. Customer / risk details**  (answer what you can; extra detail improves the underwriting view)")
        p = render_form(cat)
        d1, d2 = st.columns(2)
        levy = d1.number_input("Taxes / levies on estimated premiums (%) - enter the actual rate", 0.0, 50.0, 0.0)
        name = d2.text_input("Customer name (optional, for the quotation)")
        go = st.form_submit_button("Assess risk and apply every insurer's terms", type="primary")
    if go: st.session_state["uw"] = dict(cat=cat, p=p, levy=levy, name=name)
    S = st.session_state.get("uw")
    if not S or S["cat"] != cat:
        st.info("Fill in the details and press the button."); return
    p, levy, name = S["p"], S["levy"], S["name"]
    ex = cfg["ex"]; sub = web[web[ex]]; offering = set(sub.insurer.unique())
    fc = F[F.category.isin(cfg["fc"] + ["General"])]

    # 3. general risk profile
    ind, band = risk_profile(cat, p)
    ui.section("3. Risk profile", "general indicators from common proposal-form questions - not any insurer's rules, and they do not change premiums")
    (st.error if band.startswith("High") else st.warning if band.startswith("Elevated") else st.success)(f"**{band}**")
    st.markdown("".join(f'<span class="chip {CHIP[l]}">{ICON[l]} {t}</span>' for l, t, _ in ind), unsafe_allow_html=True)
    needs = list(dict.fromkeys(n for _, _, n in ind if n))
    with st.expander("Information and documents the underwriter is likely to ask for", expanded=bool(needs)):
        st.markdown("\n".join(f"- {n}" for n in needs) or "- Nothing special beyond the standard documents.")
        st.markdown(f"**Standard documents:** {cfg['docs']}")

    ui.section("4. Underwriting terms gathered from each insurer")
    if fc.empty:
        st.warning("No underwriting terms found yet for this type. Reload the content with 'Include policy PDFs' ticked (sidebar), or add terms to data/underwriting_rules.yaml.")
    else:
        ui.bar(fc.groupby(["insurer", "origin"]).size().unstack(fill_value=0))
        tab = fc.assign(Term=fc.topic.map(lambda t: LABEL.get(t, t)), Value=fc.value.astype(str), Source=fc.source)[["insurer", "Term", "Value", "origin", "Source", "snippet"]].rename(columns={"insurer": "Insurer", "origin": "Status", "snippet": "Evidence"})
        st.dataframe(tab, hide_index=True, column_config={"Source": st.column_config.LinkColumn("Source", display_text="open")})
        st.caption("'Verified from source' = checked by hand against the insurer's document. 'Auto-extracted - verify' = pulled from text by pattern matching: open the source and check before relying on it. Missing terms are not published or not found.")
    try:
        ql = [x for x in json.load(open("index/quote_links.json")) if x["insurer"] in offering]
        if ql:
            with st.expander("Official quote / proposal pages found on insurer sites (get real quotes here)"):
                st.markdown("\n".join(f"- **{x['insurer']}**: [{x['label']}]({x['url']})" for x in ql))
    except Exception:
        pass

    cand = sorted(offering | set(fc.insurer.unique()))
    if not cand:
        st.info("No insurer content found for this type yet. Load more content, or add manual files, then try again."); return
    A = {n: assess(n, cat, p, F) for n in cand}
    ui.section("5. This customer under each insurer's published rules")
    st.dataframe(pd.DataFrame([{"Insurer": n, "Status": ui.STATUS.get(a["status"], a["status"]), "Excess (Rs)": a["excess"], "Excess detail": "; ".join(f"{x}: {y:,.0f}" for x, y in a["parts"]) or "-",
                                "Max NCB": f"{a['ncb_cap']}%" if a["ncb_cap"] is not None else "n/p", "Published loading": f"{a['loading']}%" if a["loading"] else "-",
                                "Checks": "; ".join(a["checks"]) or "-", "Other terms": "; ".join(a["notes"]) or "-", "Not published (ask insurer)": ", ".join(a["gaps"]) or "-"} for n, a in A.items()]), hide_index=True)
    st.caption("n/p = not published. Excess items shown are those that apply to this customer; confirm with the insurer whether they add up or apply alternatively. Generic underwriting guesses are NOT used.")

    real = pd.read_csv("data/rates.csv").fillna("").to_dict("records") if os.path.exists("data/rates.csv") else []
    ui.section("6. Premiums (real quotes)")
    st.caption("For each insurer, enter the REAL quoted premium (best), or a real rate. Rows marked ASSUMPTION use one generic placeholder rate, so they cannot show real price differences. Real data can also go in data/rates.csv (category,insurer,rate,min_premium,quoted_premium,source).")
    key = f"rates3_{cat}"
    if key not in st.session_state:
        st.session_state[key] = rates_for(cat, cfg, p, offering | set(cand), cand, real, F)
    ed = st.data_editor(st.session_state[key], hide_index=True, key=key + "_ed")
    rate_col = f"Rate ({cfg['unit']})"
    feats = FEATS.get(ex, GENERIC); want = [w for w in p.get("addons", []) if w in feats]
    rows = []
    for _, r in ed[ed["Include"]].iterrows():
        a = A.get(r["Insurer"]) or assess(r["Insurer"], cat, p, F)
        q = premium(cat, p, a, r, rate_col, levy)
        txt = " ".join(sub[sub.insurer.apply(lambda x: same(x, r["Insurer"]))].text)
        hit = {f: bool(re.search(pt, txt, re.I)) for f, pt in feats.items()}
        rows.append(dict(ins=r["Insurer"], q=q, a=a, found=sum(hit.values()), got=sum(hit.get(w, False) for w in want), basis=r["Basis of figure"],
                         real=q["real"] or not str(r["Basis of figure"]).startswith("ASSUMPTION")))
    if not rows:
        st.info("Tick at least one insurer in the table."); return
    elig = [x for x in rows if x["a"]["status"] != "Outside published limits"] or rows
    mn = min(x["q"]["total"] for x in elig) or 1; mf = max(x["found"] for x in rows) or 1
    for x in rows:
        fs = x["got"] / len(want) if want else x["found"] / mf
        x["value"] = round(100 * (0.5 * mn / max(x["q"]["total"], 1) + 0.5 * fs)) if x in elig else 0
    out = pd.DataFrame([{"Insurer": x["ins"], "Status": x["a"]["status"], "Annual premium (Rs)": round(x["q"]["total"]), "Monthly (Rs)": round(x["q"]["total"] / 12), "Excess (Rs)": x["a"]["excess"],
                         "Max NCB": f"{x['a']['ncb_cap']}%" if x["a"]["ncb_cap"] is not None else "n/p", "Features found on site": x["found"],
                         "Requested cover found": f"{x['got']}/{len(want)}" if want else "n/a", "Value score": x["value"],
                         "Figure basis": "Real quote / rate" if x["real"] else "Assumption"} for x in rows]).sort_values("Value score", ascending=False)
    ui.section("7. Compare quotations")
    if (out["Figure basis"] == "Assumption").any(): st.warning("Some premiums use placeholder rates. Enter real quotes above before relying on this comparison.")
    st.dataframe(out.assign(Status=out["Status"].map(lambda v: ui.STATUS.get(v, v))), hide_index=True)
    x1, x2, x3 = st.columns(3)
    x1.markdown("**Annual premium (Rs)**"); ui.bar(out.set_index("Insurer")["Annual premium (Rs)"], into=x1)
    x2.markdown("**Excess (Rs)**"); ui.bar(out.set_index("Insurer")["Excess (Rs)"], into=x2)
    x3.markdown("**Value score (100 = best)**"); ui.bar(out.set_index("Insurer")["Value score"], into=x3)
    st.caption("Value score = 50% price (cheapest eligible = full marks) + 50% cover (share of the add-ons you asked for that appear on the insurer's pages; if none were asked, features found vs the best insurer). Insurers outside their published limits score 0. A rough guide, not advice.")
    ok = out[out["Status"] != "Outside published limits"]
    if not ok.empty:
        cheap, best = ok.sort_values("Annual premium (Rs)").iloc[0], ok.iloc[0]
        st.success(f"💰 Cheapest eligible: **{cheap['Insurer']}** (Rs {cheap['Annual premium (Rs)']:,})   |   🏆 Best value: **{best['Insurer']}** (score {best['Value score']})")
    st.download_button("Download comparison (CSV)", out.to_csv(index=False).encode(), "quotation_comparison.csv", "text/csv")

    ui.section("8. Generate quotation")
    pick = st.selectbox("Insurer", list(out["Insurer"])); x = next(r for r in rows if r["ins"] == pick); q = x["q"]
    items = [("Premium (quoted / base)", q["base"])] + ([] if q["real"] else [("Risk loading", q["loading"]), ("Add-ons", q["addons"]), ("No-claim discount", q["ncb"]), (f"Taxes / levies ({levy}%)", q["levies"])]) + [("TOTAL ANNUAL PREMIUM", q["total"])]
    st.dataframe(pd.DataFrame(items, columns=["Item", "Rs"]).assign(Rs=lambda d: d.Rs.map(lambda v: f"{v:,.0f}")), hide_index=True)
    srcs = list(dict.fromkeys(fc[fc.insurer == pick].source.tolist()))
    try:
        pdf = make_pdf(cat, p, pick, x["a"], q, name, levy, x["basis"], srcs, band)
        st.download_button("⬇️ Download quotation (PDF)", pdf, f"quotation_{pick.split()[0].lower()}.pdf", "application/pdf", type="primary")
    except Exception as e:
        st.warning(f"PDF could not be created: {e}")
