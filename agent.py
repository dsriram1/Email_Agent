"""RSS -> filter -> rank -> email digest. Usage: python agent.py [--send] [--every HOURS]"""
import argparse, hashlib, html, json, os, re, smtplib, time, urllib.request
import xml.etree.ElementTree as ET
from email.message import EmailMessage
from pathlib import Path

ATOM = "{http://www.w3.org/2005/Atom}"

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "digest-agent"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()

def parse(xml):
    for item in ET.fromstring(xml).iter():
        if item.tag not in ("item", ATOM + "entry"):
            continue
        def text(*names):
            for n in names:
                v = item.findtext(n)
                if v: return v.strip()
            return ""
        link = text("link")
        if not link:
            links = item.findall(ATOM + "link")
            alt = [l for l in links if l.get("rel", "alternate") == "alternate"]
            link = alt[0].get("href", "") if alt else ""
        summary = re.sub(r"<[^>]+>", " ", text("description", ATOM + "summary", ATOM + "content"))
        yield {"title": text("title", ATOM + "title"), "link": link,
               "summary": " ".join(html.unescape(summary).split())[:300]}

def score(article, keywords):
    total = 0
    for word, weight in keywords.items():
        pat = rf"\b{re.escape(word)}\b"
        total += weight * (3 * bool(re.search(pat, article["title"], re.I))
                           + bool(re.search(pat, article["summary"], re.I)))
    return total

def key(a):
    return hashlib.sha256((a["link"] or a["title"]).encode()).hexdigest()

def select(articles, cfg, seen):
    picked = {}
    for a in articles:
        s = score(a, cfg["keywords"])
        if s >= cfg["min_score"] and key(a) not in seen:
            picked[key(a)] = (s, a)
    return [a for _, a in sorted(picked.values(), key=lambda x: -x[0])][:cfg["max_items"]]

def send(body):
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = "DevOps digest", os.environ["SMTP_USER"], os.environ["MAIL_TO"]
    msg.set_content(body)
    with smtplib.SMTP_SSL(os.getenv("SMTP_HOST", "smtp.gmail.com"), 465, timeout=30) as s:
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        s.send_message(msg)

def run(do_send):
    cfg = json.loads(Path("config.json").read_text())
    state = Path("seen.json")
    seen = set(json.loads(state.read_text())) if state.exists() else set()
    articles = []
    for url in cfg["feeds"]:
        try:
            articles += parse(fetch(url))
        except Exception as e:
            print(f"Skipping {url}: {e}")
    chosen = select(articles, cfg, seen)
    if not chosen:
        return print("Nothing new.")
    body = "\n\n".join(f"{a['title']}\n{a['link']}\n{a['summary']}" for a in chosen)
    if not do_send:
        return print(body)          # dry run: nothing is marked as seen
    send(body)
    state.write_text(json.dumps(sorted(seen | {key(a) for a in chosen})))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--send", action="store_true")
    ap.add_argument("--every", type=float, help="repeat every N hours")
    args = ap.parse_args()
    while True:
        try:
            run(args.send)
        except Exception as e:
            if not args.every: raise
            print("Run failed:", e)
        if not args.every: break
        time.sleep(args.every * 3600)
