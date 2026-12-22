"""Official statements and open-source (OSINT) monitoring feeds.

Collects the last N hours of posts from:
  official     - government and leader channels (White House, Truth Social mirror,
                 US Department of War, Kremlin, UK Government, IAEA, UN)
  state_media  - outlets controlled by a party to the conflict (IRNA, Press TV, Fars,
                 IDF). Shown as that party's position, never as fact.
  osint        - open-source monitoring and analysis accounts with a public track
                 record (CTP-ISW, ISW, Bellingcat, GeoConfirmed, OSINTdefender, ...)

Only free, public endpoints are used: RSS/Atom, Telegram public previews
(t.me/s/<channel>), the Bluesky public AppView API, and X's public embed
timeline (best-effort; it rate-limits often and is skipped silently when it does).

Key points are extracted without an AI model: each post is filtered for relevance
to the conflict, cleaned (links, hashtags, emoji removed) and cut to its lead
sentence(s). Nothing is rewritten or inferred. Every item keeps its source link.
"""
import html
import json
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import feedparser
import requests

from policy import withheld_story

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

# kind: official | state_media | osint
# affil: short attribution shown next to every item
SOURCES = [
    # ---- Official: governments, leaders, international bodies ----
    {"name": "White House", "kind": "official", "affil": "US Government", "platform": "rss",
     "url": "https://www.whitehouse.gov/news/feed/"},
    {"name": "Donald J. Trump (Truth Social)", "kind": "official", "affil": "US President",
     "platform": "rss", "url": "https://trumpstruth.org/feed", "mirror": "trumpstruth.org archive"},
    {"name": "US Department of War", "kind": "official", "affil": "US Government", "platform": "rss",
     "url": "https://www.defense.gov/DesktopModules/ArticleCS/RSS.ashx?ContentType=9&Site=945&max=20"},
    {"name": "Kremlin", "kind": "official", "affil": "Russian Government", "platform": "rss",
     "url": "http://en.kremlin.ru/events/president/news/feed"},
    {"name": "UK Government", "kind": "official", "affil": "UK Government", "platform": "rss",
     "url": "https://www.gov.uk/search/news-and-communications.atom?keywords=iran"},
    {"name": "IAEA", "kind": "official", "affil": "UN nuclear watchdog", "platform": "rss",
     "url": "https://www.iaea.org/feeds/topnews"},
    {"name": "UN Press", "kind": "official", "affil": "United Nations", "platform": "rss",
     "url": "https://press.un.org/en/rss.xml"},
    {"name": "UN News", "kind": "official", "affil": "United Nations", "platform": "rss",
     "url": "https://news.un.org/feed/subscribe/en/news/region/middle-east/feed/rss.xml"},

    # ---- Party-controlled media (position of a party to the conflict) ----
    {"name": "IRNA", "kind": "state_media", "affil": "Iranian state media", "platform": "rss",
     "url": "https://en.irna.ir/rss"},
    {"name": "Press TV", "kind": "state_media", "affil": "Iranian state media", "platform": "telegram",
     "handle": "presstv"},
    {"name": "Fars News", "kind": "state_media", "affil": "Iranian media", "platform": "telegram",
     "handle": "farsna"},
    {"name": "Israel Defense Forces", "kind": "state_media", "affil": "Israeli official channel", "platform": "telegram",
     "handle": "idfofficial"},

    # ---- OSINT and conflict analysis ----
    {"name": "CTP-ISW Iran Update", "kind": "osint", "affil": "Critical Threats / ISW", "platform": "bluesky",
     "handle": "criticalthreats.bsky.social"},
    {"name": "ISW", "kind": "osint", "affil": "Institute for the Study of War", "platform": "bluesky",
     "handle": "thestudyofwar.bsky.social"},
    {"name": "Bellingcat", "kind": "osint", "affil": "Open-source investigations", "platform": "bluesky",
     "handle": "bellingcat.com"},
    {"name": "Eliot Higgins", "kind": "osint", "affil": "Bellingcat founder", "platform": "bluesky",
     "handle": "eliothiggins.bsky.social"},
    {"name": "Christiaan Triebert", "kind": "osint", "affil": "NYT Visual Investigations", "platform": "bluesky",
     "handle": "trbrtc.bsky.social"},
    {"name": "Aric Toler", "kind": "osint", "affil": "NYT Visual Investigations", "platform": "bluesky",
     "handle": "aric.bsky.social"},
    {"name": "GeoConfirmed", "kind": "osint", "affil": "Geolocation project", "platform": "bluesky",
     "handle": "geoconfirmed.org"},
    {"name": "Amwaj.media", "kind": "osint", "affil": "Regional analysis", "platform": "bluesky",
     "handle": "amwajmedia.bsky.social"},
    {"name": "OSINTdefender", "kind": "osint", "affil": "OSINT aggregator", "platform": "telegram",
     "handle": "OSINTdefender"},
    # X, best-effort via the public embed timeline (no account, no login)
    {"name": "OSINTdefender (X)", "kind": "osint", "affil": "OSINT aggregator", "platform": "x",
     "handle": "sentdefender", "dedupe_with": "OSINTdefender"},
    {"name": "Aurora Intel (X)", "kind": "osint", "affil": "OSINT aggregator", "platform": "x",
     "handle": "AuroraIntel"},
    {"name": "Faytuks News (X)", "kind": "osint", "affil": "OSINT aggregator", "platform": "x",
     "handle": "Faytuks"},
    {"name": "GeoConfirmed (X)", "kind": "osint", "affil": "Geolocation project", "platform": "x",
     "handle": "GeoConfirmed"},
]

KIND_LABEL = {"official": "Official statement", "state_media": "Party-controlled media", "osint": "OSINT"}
KIND_LABEL_FA = {"official": "بیانیه رسمی", "state_media": "رسانه وابسته به طرف درگیر", "osint": "اوسینت"}

# Relevance to the Iran conflict. A strong term alone qualifies a post. Otherwise it
# needs both a regional term and a conflict term, so that Security Council items on
# Haiti or Libya, or general foreign-policy releases, stay out.
STRONG = re.compile(
    r"\b(iran\w*|tehran|irgc|khamenei|pezeshkian|araghchi|hormuz|natanz|fordow|isfahan|"
    r"bushehr|bandar abbas|kharg|quds force|basij|hezbollah|houthi\w*|ansar ?allah)\b"
    r"|\u0627\u06cc\u0631\u0627\u0646|\u062a\u0647\u0631\u0627\u0646|\u0633\u067e\u0627\u0647|\u062e\u0627\u0645\u0646\u0647|\u067e\u0632\u0634\u06a9\u06cc\u0627\u0646|\u0639\u0631\u0627\u0642\u0686\u06cc|\u0647\u0631\u0645\u0632|\u0646\u0637\u0646\u0632|\u0641\u0631\u062f\u0648|\u062d\u0632\u0628.?\u0627\u0644\u0644\u0647|\u062d\u0648\u062b\u06cc", re.I)
REGION = re.compile(
    r"\b(israel\w*|idf|netanyahu|centcom|persian gulf|gulf states|red sea|middle east|"
    r"lebanon|iraq\w*|yemen\w*)\b|اسرائیل|خلیج فارس|لبنان|عراق|یمن", re.I)
CONFLICT = re.compile(
    r"\b(enrichment|uranium|nuclear|sanction\w*|ceasefire|truce|missile\w*|ballistic|"
    r"drone\w*|strike\w*|airstrike\w*|retaliat\w+|attack\w*|carrier|b-2|tanker\w*|"
    r"escalat\w+|snapback|negotiat\w+|talks|war|blockade|seiz\w+|mines?|navy|naval)\b"
    r"|موشک|پهپاد|حمله|آتش.?بس|مذاکره|تحریم|غنی.?سازی|هسته|انتقام|تلافی|جنگ", re.I)

TOPICS = [
    ("conflict", re.compile(r"\b(strike\w*|airstrike\w*|missile\w*|drone\w*|attack\w*|intercept\w*|"
                            r"launch\w*|explosion\w*|bomb\w*|retaliat\w+|deploy\w*|carrier|air ?defen[cs]e)\b"
                            r"|حمله|موشک|پهپاد|انفجار|رهگیری|پدافند|تلافی|انتقام", re.I)),
    ("diplomacy", re.compile(r"\b(talks|negotiat\w+|ceasefire|truce|agreement|deal|envoy|summit|"
                             r"meeting|call with|mediat\w+|security council|resolution)\b"
                             r"|مذاکره|آتش.?بس|توافق|دیدار|گفتگو|میانجی", re.I)),
    ("nuclear", re.compile(r"\b(nuclear|enrichment|uranium|iaea|centrifuge\w*|npt|snapback)\b"
                           r"|هسته|غنی.?سازی|اورانیوم|آژانس", re.I)),
    ("economic", re.compile(r"\b(sanction\w*|oil|tanker\w*|shipping|export\w*|tariff\w*|hormuz)\b"
                            r"|تحریم|نفت|نفتکش|کشتیرانی|هرمز", re.I)),
]

URL_RE = re.compile(r"https?://\S+|www\.\S+|\b[\w-]+\.(com|org|net|gov|ir|il|uk|io|co)/\S*")
HASHTAG_RE = re.compile(r"(?<!\w)#\w+")
# Emoji, pictographs, flags, dingbats, variation selectors, zero-width joiners
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF"
                      "\U00002B00-\U00002BFF\uFE0F\u200D\u2190-\u21FF\u25A0-\u25FF]+")
SENT_RE = re.compile(r"(?<=[.!?؟])\s+")


def _get(url, **kw):
    r = requests.get(url, headers={"User-Agent": UA}, timeout=20, **kw)
    r.raise_for_status()
    return r


def clean(text):
    t = re.sub(r"</b>\s*(<br\s*/?>\s*)+", ". ", text or "", flags=re.I)  # Telegram headline + body
    t = html.unescape(re.sub(r"<br\s*/?>", "\n", t, flags=re.I))
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"^\s*RT\s*@\s*\w+:?\s*", "", t)  # reposts keep the original text
    t = URL_RE.sub("", t)
    t = HASHTAG_RE.sub("", t)
    t = EMOJI_RE.sub("", t)
    t = re.sub(r"^\s*(BREAKING|JUST IN|URGENT|NEW|UPDATE|MORE|فوری)\s*[:\-|]+\s*", "", t, flags=re.I)
    t = re.sub(r"(\s*@\w+)+\s*$", "", t)  # trailing channel signatures
    t = re.sub(r"\s*\n+\s*", " ", t)
    t = re.sub(r"[\u200b-\u200d\u2060]+(?=\s|$)|^[\s\u200b-\u200d\u2060]+", "", t)  # stray zero-width chars
    return re.sub(r"\s{2,}", " ", t).strip(" -|:")


def key_point(text, limit=240):
    """Lead sentence(s) of the cleaned post, verbatim, capped at `limit` characters."""
    t = clean(text)
    if len(t) <= limit:
        return t
    out = ""
    for s in SENT_RE.split(t):
        if len(out) + len(s) + 1 > limit:
            break
        out = f"{out} {s}".strip()
    if not out:  # one long sentence: cut on a word boundary
        out = t[:limit].rsplit(" ", 1)[0] + " ..."
    return out


HARD = re.compile(r"\b(irgc|khamenei|hormuz|natanz|fordow|quds force|hezbollah|houthi\w*)\b"
                  r"|\u0633\u067e\u0627\u0647|\u062e\u0627\u0645\u0646\u0647|\u0647\u0631\u0645\u0632|\u0646\u0637\u0646\u0632|\u0641\u0631\u062f\u0648|\u062d\u0632\u0628.?\u0627\u0644\u0644\u0647|\u062d\u0648\u062b\u06cc", re.I)


def relevance(text):
    """0 = not relevant. A post needs Iran or a regional actor AND a conflict term,
    or a term that is itself conflict-specific (IRGC, Hormuz, Natanz, ...). This keeps
    out e.g. state-media sport and culture items that merely mention Iran."""
    strong = len(STRONG.findall(text))
    region = len(REGION.findall(text))
    conflict = len(CONFLICT.findall(text))
    hard = len(HARD.findall(text))
    if hard or ((strong or region) and conflict):
        return strong * 3 + region + conflict + hard
    return 0


def topics(text):
    return [name for name, rx in TOPICS if rx.search(text)]


# ---------- fetchers: each returns [(published_utc, text, link)] ----------
def fetch_rss(src):
    feed = feedparser.parse(_get(src["url"]).content)
    out = []
    for e in feed.entries:
        t = e.get("published_parsed") or e.get("updated_parsed")
        if not t:
            continue
        when = datetime(*t[:6], tzinfo=timezone.utc)
        title = (e.get("title") or "").strip()
        body = e.get("summary") or ""
        # Truth Social mirror: titles are the post itself (or "Image post ..."); use the body
        if src["url"].startswith("https://trumpstruth.org"):
            text = body if not title.lower().startswith(("image post", "video post")) else ""
        else:
            text = f"{title}. {body}" if body else title
        out.append((when, text, e.get("link")))
    return out


def fetch_telegram(src):
    page = _get(f"https://t.me/s/{src['handle']}").text
    out = []
    for block in page.split('<div class="tgme_widget_message_wrap')[1:]:
        post = re.search(r'data-post="([^"]+)"', block)
        when = re.search(r'<time datetime="([^"]+)"', block)
        body = re.search(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', block, re.S)
        if not (post and when and body):
            continue
        try:
            t = datetime.fromisoformat(when.group(1)).astimezone(timezone.utc)
        except ValueError:
            continue
        out.append((t, body.group(1), f"https://t.me/{post.group(1)}"))
    return out


def fetch_bluesky(src):
    r = _get("https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed",
             params={"actor": src["handle"], "limit": 40, "filter": "posts_no_replies"}).json()
    out = []
    for it in r.get("feed", []):
        if it.get("reason"):  # skip reposts of other accounts
            continue
        p = it.get("post", {})
        rec = p.get("record", {})
        try:
            t = datetime.fromisoformat(rec.get("createdAt", "").replace("Z", "+00:00")).astimezone(timezone.utc)
        except ValueError:
            continue
        text = rec.get("text", "")
        ext = (p.get("embed") or {}).get("external") or {}
        if ext.get("title"):  # link cards (e.g. ISW reports) carry the headline here
            text = f"{text} {ext['title']}. {ext.get('description', '')}"
        rkey = p.get("uri", "").rsplit("/", 1)[-1]
        out.append((t, text, f"https://bsky.app/profile/{src['handle']}/post/{rkey}"))
    return out


def fetch_x(src):
    """X public embed timeline. No login. Often rate-limited; caller skips on failure."""
    page = _get(f"https://syndication.twitter.com/srv/timeline-profile/screen-name/{src['handle']}").text
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', page, re.S)
    if not m:
        raise ValueError("no embed data")
    data = json.loads(m.group(1))
    entries = data.get("props", {}).get("pageProps", {}).get("timeline", {}).get("entries", [])
    out = []
    for en in entries:
        tw = (en.get("content") or {}).get("tweet") or {}
        if not tw or tw.get("retweeted_status"):
            continue
        try:
            t = parsedate_to_datetime(tw["created_at"]).astimezone(timezone.utc)
        except Exception:
            continue
        text = tw.get("full_text") or tw.get("text") or ""
        out.append((t, text, f"https://x.com/{src['handle']}/status/{tw.get('id_str')}"))
    return out


FETCH = {"rss": fetch_rss, "telegram": fetch_telegram, "bluesky": fetch_bluesky, "x": fetch_x}


def _tokens(s):
    return set(re.findall(r"\w{4,}", s.lower()))


def fetch_statements(now, hours=24, official_hours=72, per_source=4):
    """Relevant posts from all sources in the window, newest first, near-duplicates removed.

    Officials address the conflict less often than monitoring accounts, so their window
    is longer (72h by default); each item carries its own timestamp.
    """
    items, status = [], {}
    for src in SOURCES:
        try:
            raw = FETCH[src["platform"]](src)
        except Exception as e:
            status[src["name"]] = f"unavailable ({type(e).__name__})"
            continue
        since = now - timedelta(hours=official_hours if src["kind"] == "official" else hours)
        kept = []
        for when, text, link in raw:
            if when < since or when > now + timedelta(minutes=10):
                continue
            plain = clean(text)
            rel = relevance(plain)
            if not rel or len(plain) < 25:
                continue
            if withheld_story(plain):  # security forces, unrest and armed-forces wording: dropped
                continue
            kept.append({
                "source": src["name"], "kind": src["kind"], "affil": src["affil"],
                "platform": src["platform"], "via": src.get("mirror"),
                "point": key_point(text), "topics": topics(plain), "relevance": rel,
                "link": link, "published_utc": when.isoformat(timespec="minutes"),
            })
        kept.sort(key=lambda x: (x["relevance"], x["published_utc"]), reverse=True)
        items += kept[:per_source - 1 if src["kind"] == "state_media" else per_source]
        status[src["name"]] = f"{len(raw)} posts, {len(kept)} relevant"

    # Drop near-duplicates (same claim relayed by several accounts), keep the earliest
    items.sort(key=lambda x: x["published_utc"])
    out, seen = [], []
    for it in items:
        tok = _tokens(it["point"])
        if any(len(tok & s) / max(1, len(tok | s)) > 0.6 for s in seen):
            continue
        seen.append(tok)
        out.append(it)
    out.sort(key=lambda x: x["published_utc"], reverse=True)
    return out, status


def pick(items, n=8):
    """Balanced selection for the brief: round-robin over official, OSINT and party media,
    each ranked by relevance, so no single type crowds out the others."""
    queues = [sorted([i for i in items if i["kind"] == k], key=lambda x: (x["relevance"], x["published_utc"]),
                     reverse=True) for k in ("official", "osint", "state_media")]
    chosen = []
    while len(chosen) < n and any(queues):
        for q in queues:
            if q and len(chosen) < n:
                chosen.append(q.pop(0))
    return sorted(chosen, key=lambda x: x["published_utc"], reverse=True)


if __name__ == "__main__":
    now = datetime.now(timezone.utc)
    items, status = fetch_statements(now)
    for k, v in status.items():
        print(f"{k:<34}{v}")
    print()
    for it in pick(items, 12):
        print(f"[{KIND_LABEL[it['kind']]}] {it['source']} ({it['affil']}) {it['published_utc']} {it['topics']}")
        print(f"   {it['point']}")
        print(f"   {it['link']}")
