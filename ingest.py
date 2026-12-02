"""Load insurer content -> split -> embed -> FAISS.
Sources: (1) website pages incl. news/promotion pages, (2) social links found on each site,
(3) social posts via OFFICIAL routes only: CSV import, Facebook Graph API, YouTube Data API,
(4) manual text files."""
import csv, io, json, os, pathlib, re, time, urllib.robotparser as rp
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse, urljoin, urldefrag
import requests, yaml
from bs4 import BeautifulSoup
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from facts import extract_facts

UA = "BrokerAdvisorStudentProject/0.3"
EMB = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
KEY = re.compile(r"product|insur|plan|cover|motor|vehicle|health|medical|life|travel|fire|accident|personal|individual|corporate|sme|takaful|protect|saving|pension|news|promo|offer|blog|media|update|campaign|quot|premium|rate|calculator|price", re.I)
NEWS = re.compile(r"news|promo|offer|blog|media|update|campaign", re.I)
SKIP = re.compile(r"\.(pdf|jpe?g|png|gif|zip|docx?|xlsx?)(\?|$)|login|career|tender|csr|annual-report|investor|complaint|branch", re.I)
SOCIAL = {"facebook": "facebook.com", "linkedin": "linkedin.com", "youtube": "youtube.com", "instagram": "instagram.com", "tiktok": "tiktok.com", "x": "twitter.com"}
MAX_PAGES = 10
MAX_PDFS = 6
PDFKEY = re.compile(r"policy|ipid|proposal|brochure|wording|terms|schedule|leaflet|benefit|product|cover|plan", re.I)
QLINK = re.compile(r"quot|calculator|buy[- ]?online|get[- ]a[- ]quote|proposal|renew", re.I)
INCLUDE_PDFS = True

@lru_cache(maxsize=1)
def embeddings():
    return HuggingFaceEmbeddings(model_name=EMB)  # one shared copy keeps memory low on free hosting

_robots = {}

def allowed(url):
    p = urlparse(url); base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        r = rp.RobotFileParser(base + "/robots.txt")
        try:
            requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=10); r.read()
        except Exception:
            r = None
        _robots[base] = r
    return True if _robots[base] is None else _robots[base].can_fetch(UA, url)

def get(url):
    try:
        if not allowed(url): return None
        h = requests.get(url, headers={"User-Agent": UA}, timeout=20); h.raise_for_status()
        return h.text
    except Exception:
        return None

def text_of(soup):
    for t in soup(["script", "style", "nav", "footer", "header", "noscript", "form"]): t.decompose()
    return " ".join(soup.get_text(" ").split())

def D(ins, text, source, kind="web", platform="website", date="", title="", image=""):
    return Document(page_content=text, metadata={"insurer": ins, "kind": kind, "platform": platform,
                                                 "date": date, "title": title, "source": source, "image": image})

def pdf_text(url):
    try:
        if not allowed(url): return ""
        r = requests.get(url, headers={"User-Agent": UA}, timeout=30); r.raise_for_status()
        if len(r.content) > 15_000_000: return ""
        from pypdf import PdfReader
        return " ".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(r.content)).pages[:30])[:150000]
    except Exception:
        return ""

def crawl(ins):
    home = ins["url"]; host = urlparse(home).netloc.replace("www.", "")
    html = get(home)
    if not html: return ins, [], {}, "unreachable or blocked", [], [], []
    soup = BeautifulSoup(html, "html.parser")
    links, soc = [], {}
    for a in soup.find_all("a", href=True):
        u = urldefrag(urljoin(home, a["href"]))[0]; d = urlparse(u).netloc.replace("www.", "")
        for k, dom in SOCIAL.items():
            if dom in d or (k == "x" and d == "x.com"): soc.setdefault(k, u)
        if d != host or SKIP.search(u) or u.rstrip("/") == home.rstrip("/"): continue
        if (KEY.search(u) or KEY.search(a.get_text(" "))) and u not in links: links.append(u)
    docs, facts, pdfs, qlinks, cards = [], [], [], [], []
    for u in [home] + links[: MAX_PAGES - 1]:
        page = html if u == home else get(u)
        if not page: continue
        s = BeautifulSoup(page, "html.parser"); title = s.title.get_text(strip=True) if s.title else ""
        for a in s.find_all("a", href=True):
            h = urldefrag(urljoin(u, a["href"]))[0]; label = a.get_text(" ")
            if h.lower().split("?")[0].endswith(".pdf") and (PDFKEY.search(h) or PDFKEY.search(label)) and h not in pdfs: pdfs.append(h)
            if urlparse(h).netloc.replace("www.", "") == host and QLINK.search(h + " " + label) and h not in [x[1] for x in qlinks]: qlinks.append((label.strip()[:60] or "quote / proposal", h))
        if NEWS.search(u) or u == home:
            cards += extract_cards(ins["name"], s, u, require_date=(u == home))
        txt = text_of(s)
        if len(txt) > 200:
            docs.append(D(ins["name"], txt, u, "news" if NEWS.search(u) else "web", "website", "", title))
            facts += extract_facts(ins["name"], txt, u, title + " " + u)
        time.sleep(0.5)
    n_pdf = 0
    if INCLUDE_PDFS:
        for pu in pdfs[:MAX_PDFS]:
            t = pdf_text(pu)
            if len(t) > 300:
                n_pdf += 1; name = pu.rsplit("/", 1)[-1].replace("%20", " ")[:80]
                docs.append(D(ins["name"], t, pu, "policydoc", "pdf", "", name))
                facts += extract_facts(ins["name"], t, pu, name + " " + pu)
    msg = f"{len(docs)} docs ({n_pdf} PDFs), {len(facts)} underwriting facts" if docs else "no readable text (JS site?) - add manual/social file"
    uniq = list({c["url"]: c for c in cards}.values())[:16]
    return ins, docs, soc, msg, facts, qlinks[:6], uniq


from dateutil import parser as _dp
MONTHS = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
DATE_RES = [re.compile(r"\b\d{4}-\d{2}-\d{2}\b"), re.compile(r"\b" + MONTHS + r"\.?\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4}\b", re.I),
            re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?\s+" + MONTHS + r"\.?,?\s+\d{4}\b", re.I)]
CARD_CATS = [("Awards", r"award|winner|recogni|honou?r"), ("Claims", r"claim|settle|payout"), ("Health", r"health|medical|hospital|wellness"), ("Motor", r"motor|vehicle|\bcar\b"),
             ("Life", r"\blife\b|pension|policyholder|bonus"), ("CSR", r"csr|donat|community|scholarship|charity|sustainab"), ("Offers", r"offer|promo|discount|campaign|win\b"),
             ("Travel", r"travel"), ("Events", r"event|launch|opening|workshop|seminar|conference|partner"), ("Results", r"result|profit|premium income|financial")]

def find_date(text):
    for r in DATE_RES:
        m = r.search(text or "")
        if m:
            try:
                return _dp.parse(m.group(0)).strftime("%Y-%m-%d")
            except Exception:
                pass
    return ""

def guess_cat(text):
    for c, p in CARD_CATS:
        if re.search(p, text or "", re.I): return c
    return "News"

def extract_cards(name, soup, base, require_date=False):
    """News/blog cards (title, link, image, date, category) from a listing page. Must run BEFORE text_of() strips the page."""
    cards, seen = [], set()
    host = urlparse(base).netloc.replace("www.", "")
    for a in soup.find_all("a", href=True):
        url = urldefrag(urljoin(base, a["href"]))[0]
        if url in seen or SKIP.search(url) or url.rstrip("/") == base.rstrip("/") or urlparse(url).netloc.replace("www.", "") != host: continue
        box = a.find_parent(["article", "li", "div"]) or a
        img = a.find("img") or box.find("img")
        src = ""
        if img:
            src = img.get("data-src") or img.get("data-lazy-src") or img.get("data-original") or img.get("src") or ""
            if not src or src.startswith("data:") or re.search(r"logo|icon|sprite|avatar|placeholder", src + (img.get("alt") or ""), re.I): src = ""
        small = len(box.find_all("a")) <= 3  # a big container holds many cards: do not borrow its heading or date
        if not small: box = a
        h = box.find(["h1", "h2", "h3", "h4", "h5"])
        title = " ".join(((h.get_text(" ", strip=True) if h else "") or a.get_text(" ", strip=True) or (img.get("alt") if img else "") or "").split())[:140]
        if len(title) < 15 or re.search(r"read more|learn more|click here|view all|see all", title, re.I): continue
        text = " ".join(box.get_text(" ", strip=True).split())[:400]
        date = find_date(text)
        if require_date and not date: continue
        if not src and not date and not (15 < len(a.get_text(strip=True)) < 160): continue
        cards.append({"insurer": name, "title": title, "url": url, "image": urljoin(base, src) if src else "", "date": date, "category": guess_cat(title + " " + text[:200]), "platform": "website"})
        seen.add(url)
        if len(cards) >= 12: break
    return cards

# ---- official social routes -------------------------------------------------
def fb_posts(name, page, token):
    try:
        r = requests.get(f"https://graph.facebook.com/v21.0/{page}/posts", timeout=20, params={
            "fields": "message,created_time,permalink_url,full_picture", "limit": 25, "access_token": token}).json()
        return [D(name, p["message"], p.get("permalink_url", ""), "social", "facebook", p.get("created_time", "")[:10], image=p.get("full_picture", ""))
                for p in r.get("data", []) if p.get("message")]
    except Exception:
        return []

def yt_videos(name, channel, key):
    try:
        r = requests.get("https://www.googleapis.com/youtube/v3/search", timeout=20, params={
            "part": "snippet", "channelId": channel, "order": "date", "maxResults": 25, "type": "video", "key": key}).json()
        return [D(name, f"{i['snippet']['title']}. {i['snippet']['description']}",
                  f"https://www.youtube.com/watch?v={i['id']['videoId']}", "social", "youtube", i["snippet"]["publishedAt"][:10], image=i["snippet"].get("thumbnails", {}).get("high", {}).get("url", ""))
                for i in r.get("items", [])]
    except Exception:
        return []

def csv_posts():
    """data/social/*.csv with columns: insurer,platform,date,url,text (posts you copied from public pages)."""
    out = []
    for f in pathlib.Path("data/social").glob("*.csv"):
        for r in csv.DictReader(open(f, encoding="utf-8-sig")):
            if r.get("text"):
                out.append(D(r.get("insurer", "?"), r["text"], r.get("url", ""), "social", r.get("platform", "social"), r.get("date", ""), image=r.get("image", "")))
    return out

def build_index(progress=None, include_pdfs=True):
    global INCLUDE_PDFS
    INCLUDE_PDFS = include_pdfs
    cfg = yaml.safe_load(open("insurers.yaml"))["insurers"]
    docs, status, links, allfacts, qlinks, allcards, done = [], [], [], [], [], [], 0
    fb, yt = os.getenv("FB_ACCESS_TOKEN"), os.getenv("YOUTUBE_API_KEY")
    with ThreadPoolExecutor(max_workers=6) as ex:
        for ins, d, soc, msg, facts, ql, cards in ex.map(crawl, cfg):
            docs += d; allfacts += facts; allcards += cards
            qlinks += [{"insurer": ins["name"], "label": l, "url": u} for l, u in ql]
            if fb and ins.get("facebook_page"): docs += fb_posts(ins["name"], ins["facebook_page"], fb)
            if yt and ins.get("youtube_channel"): docs += yt_videos(ins["name"], ins["youtube_channel"], yt)
            status.append({"insurer": ins["name"], "result": msg})
            links.append({"insurer": ins["name"], **soc})
            done += 1
            if progress: progress(done / len(cfg), f"{ins['name']}: {msg}")
    docs += csv_posts()
    for f in pathlib.Path("data/manual").glob("*__*.txt"):
        name, cat = f.stem.split("__", 1)
        txt = f.read_text(encoding="utf-8")
        docs.append(D(name, txt, f"manual:{f.name}", "web", "manual", "", cat))
        allfacts += extract_facts(name, txt, f"manual:{f.name}", cat)
    if not docs: raise RuntimeError("No content could be loaded.")
    chunks = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=120).split_documents(docs)
    FAISS.from_documents(chunks, embeddings()).save_local("index")
    json.dump(status, open("index/status.json", "w")); json.dump(links, open("index/social_links.json", "w"))
    json.dump(allfacts, open("index/facts.json", "w")); json.dump(qlinks, open("index/quote_links.json", "w")); json.dump(allcards, open("index/news_cards.json", "w"))
    return status

if __name__ == "__main__":
    build_index(lambda p, m: print(f"{p:.0%} {m}"))
