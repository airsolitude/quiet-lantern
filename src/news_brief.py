"""Daily news brief + escalation level, posted to Telegram.

Escalation level is NOT a prediction. It is a transparent score comparing the
last 24h of field reports reports with the previous 6-day average, plus how often
trusted outlets are reporting escalation vs. de-escalation. Every input is shown
in the post so readers can judge it themselves.

BRIEF_MODE=daily  -> always post the full brief
BRIEF_MODE=check  -> post only if the level rises to High/Severe, or the 1-week chance
                     that fighting resumes (Polymarket) reaches 50%+ and is up 15+ points
BRIEF_MODE=page   -> build brief.json for the web page only, never post
DRY_RUN=true      -> build everything, post nothing
"""
import html
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

import feedparser
import pytz
import requests

from war_odds import get_odds

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
STATE_PATH = os.path.join(DATA_DIR, "brief_state.json")
OUT_JSON = os.path.join(DATA_DIR, "brief.json")
OUT_TXT = os.path.join(DATA_DIR, "brief.txt")

MODE = os.getenv("BRIEF_MODE", "daily")
DRY_RUN = os.getenv("DRY_RUN", "false").lower() == "true"
TEHRAN = pytz.timezone("Asia/Tehran")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

# (name, url, iran_only_feed)
FEEDS = [
    ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml", False),
    ("BBC Persian", "https://feeds.bbci.co.uk/persian/rss.xml", False),
    ("BBC News", "https://feeds.bbci.co.uk/news/world/middle_east/rss.xml", False),
    ("Reuters", "https://news.google.com/rss/search?q=Iran+site:reuters.com&hl=en-US&gl=US&ceid=US:en", False),
    ("AP", "https://news.google.com/rss/search?q=Iran+site:apnews.com&hl=en-US&gl=US&ceid=US:en", False),
    ("news outlet", "", True),
    ("DW", "https://rss.dw.com/rdf/rss-en-world", False),
]

# Iran-specific only: Gaza/Yemen/Europe stories shouldn't move Iran's level
RELEVANT = re.compile(r"\b(iran\w*|tehran|irgc|hormuz|khamenei|isfahan|natanz|fordow|bandar abbas)\b|ایران|تهران|سپاه|هرمز|خامنه", re.I)
ESCALATION = re.compile(
    r"\b(strike[sd]?|airstrike[s]?|missile[s]?|drone attack|attack(ed|s)?|bomb(ed|ing)?|explosion[s]?|evacuat\w+|"
    r"retaliat\w+|ultimatum|mobiliz\w+|carrier strike|deploy\w*|airspace (closed|closure)|war)\b"
    r"|حمله|موشک|پهپاد|انفجار|تخلیه|بمباران|تلافی|جنگ",
    re.I,
)
DEESCALATION = re.compile(r"\b(ceasefire|truce|talks|negotiat\w+|de-?escalat\w+|diplomac\w+|agreement)\b|آتش.?بس|مذاکره|توافق", re.I)

FEED_API = ""
FEED_HEADERS = {"User-Agent": UA, "Origin": "", "Referer": ""}
KINETIC = {"targets", "newTargets", "strikePoint", "FieldReport", "MaritimeEvents"}
LEVELS = ["Low", "Elevated", "High", "Severe"]
LEVELS_FA = {"Low": "پایین", "Elevated": "افزایش‌یافته", "High": "بالا", "Severe": "بحرانی"}
LEVEL_ICON = {"Low": "🟢", "Elevated": "🟡", "High": "🟠", "Severe": "🔴"}


def _ts(v):
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None


# ---------- field reports activity ----------
def report_counts(now):
    s = requests.Session()
    s.headers.update(FEED_HEADERS)
    layers = {l["id"]: l["key"] for l in s.get(f"{FEED_API}/layers", timeout=20).json().get("data", [])}
    start = now - timedelta(days=7)
    last24 = {}
    prior = {}
    cursor = None
    for _ in range(40):  # hard cap on pages
        params = {"limit": 50}
        if cursor:
            params["before"] = cursor
        page = s.get(f"{FEED_API}/features/feed", params=params, timeout=20).json()
        batch = page.get("data", [])
        done = False
        for it in batch:
            t = _ts(it.get("createdAt"))
            if not t or t < start:
                done = True
                break
            key = layers.get(it.get("layerId"), "other")
            bucket = last24 if t >= now - timedelta(hours=24) else prior
            bucket[key] = bucket.get(key, 0) + 1
        if done or not batch or not page.get("hasMore") or not page.get("nextCursor"):
            break
        cursor = page["nextCursor"]
    return last24, prior


# ---------- News ----------
def fetch_news(now):
    items, seen = [], set()
    for name, url, iran_only in FEEDS:
        try:
            r = requests.get(url, headers={"User-Agent": UA}, timeout=20)
            r.raise_for_status()
            feed = feedparser.parse(r.content)
        except Exception as e:
            print(f"Feed {name} failed: {type(e).__name__}")
            continue
        for e in feed.entries:
            t = e.get("published_parsed") or e.get("updated_parsed")
            if not t:
                continue
            when = datetime(*t[:6], tzinfo=timezone.utc)
            if when < now - timedelta(hours=24):
                continue
            title = re.sub(r"\s+-\s+(Reuters|AP News)$", "", (e.get("title") or "").strip())
            text = f"{title} {e.get('summary', '')}"
            if not iran_only and not RELEVANT.search(text):
                continue
            k = title.lower()[:80]
            if k in seen:
                continue
            seen.add(k)
            items.append({
                "source": name, "title": title, "link": e.get("link"),
                "published_utc": when.isoformat(timespec="minutes"),
                "escalation": bool(ESCALATION.search(text)),
                "deescalation": bool(DEESCALATION.search(text)),
            })
    items.sort(key=lambda x: x["published_utc"], reverse=True)
    return items


# ---------- Score ----------
def score(last24, prior, news):
    kin24 = sum(v for k, v in last24.items() if k in KINETIC)
    kin_base = sum(v for k, v in prior.items() if k in KINETIC) / 6.0
    evac24 = last24.get("evacArea", 0)
    notam24 = last24.get("notam", 0)
    esc = sum(1 for n in news if n["escalation"])
    deesc = sum(1 for n in news if n["deescalation"])
    ratio = (kin24 + 1) / (kin_base + 1)

    pts, why = 0, []
    if ratio >= 3:
        pts += 2
    elif ratio >= 1.5:
        pts += 1
    why.append(f"Attack/strike/field reports: {kin24} in 24h vs {kin_base:.0f}/day average ({ratio:.1f}x)")
    if evac24:
        pts += 2
    why.append(f"Evacuation warnings: {evac24}")
    if notam24:
        pts += 1
    why.append(f"Airspace notices: {notam24}")
    if esc >= 15:
        pts += 2
    elif esc >= 5:
        pts += 1
    if deesc >= 5 and deesc > esc / 2:
        pts -= 1
    why.append(f"Headlines on escalation: {esc} | on talks/ceasefire: {deesc} (of {len(news)})")

    level = LEVELS[0 if pts <= 1 else 1 if pts <= 3 else 2 if pts <= 5 else 3]
    return level, max(pts, 0), why


def odds_lines(odds):
    if not odds.get("rows"):
        return [f"<i>Market odds unavailable ({html.escape(odds.get('error', ''))})</i>"]
    out = ["📊 <b>Chance fighting resumes</b> | احتمال ازسرگیری جنگ"]
    for pair in dict.fromkeys(r["pair"] for r in odds["rows"]):
        parts = [f"<b>{r['pct']}%</b> by {r['deadline'][:6]} (1 {r['horizon']})"
                 for r in odds["rows"] if r["pair"] == pair]
        out.append(f"• {pair}: " + " · ".join(parts))
    out.append("<i>Polymarket crowd odds that the ceasefire breaks, not certainty.</i>")
    return out


def week_max(odds):
    return max([r["pct"] for r in odds.get("rows", []) if r["horizon"] == "week"] or [0])


def build_message(level, why, news, now, odds):
    stamp = now.astimezone(TEHRAN).strftime("%Y-%m-%d %H:%M")
    lines = odds_lines(odds) + [
        f"<i>{stamp} Tehran</i>",
        "",
        f"{LEVEL_ICON[level]} <b>On-the-ground activity: {level}</b> | فعالیت میدانی: {LEVELS_FA[level]}",
    ] + [f"• {html.escape(w)}" for w in why] + ["", "<b>Top headlines (24h)</b>"]
    picks = [n for n in news if n["escalation"]][:6] + [n for n in news if not n["escalation"]][:2]
    for n in picks[:8]:
        lines.append(f'• <a href="{html.escape(n["link"] or "")}">{html.escape(n["title"])}</a> ({n["source"]})')
    lines += [
        "",
        "<i>Not a prediction. Based on field reports reports and trusted outlets. | این پیش‌بینی نیست.</i>",
        "🆔 @urbantransitmesh",
    ]
    msg = "\n".join(lines)
    return msg[:4000]


def tg_reason(e):
    """Safe failure reason: HTTP status + Telegram's description. Never includes the URL/token."""
    resp = getattr(e, "response", None)
    if resp is None:
        return type(e).__name__
    try:
        desc = resp.json().get("description", "")
    except Exception:
        desc = ""
    return f"HTTP {resp.status_code} {desc}".strip()


def post(msg):
    token, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("Missing TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID")
        sys.exit(1)
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": chat, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": "true"},
            timeout=30,
        )
        r.raise_for_status()
    except Exception as e:
        print(f"Telegram post failed: {tg_reason(e)}")
        sys.exit(1)


def main():
    now = datetime.now(timezone.utc)
    os.makedirs(DATA_DIR, exist_ok=True)
    try:
        last24, prior = report_counts(now)
    except Exception as e:
        print(f"field reports unavailable: {type(e).__name__}")
        last24, prior = {}, {}
    news = fetch_news(now)
    level, pts, why = score(last24, prior, news)
    odds = get_odds(now)
    msg = build_message(level, why, news, now, odds)

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({"level": level, "points": pts, "why": why, "reports_last24": last24,
                   "reports_prior6d": prior, "news": news, "odds": odds, "generated_utc": now.isoformat()}, f,
                  indent=2, ensure_ascii=False)
    with open(OUT_TXT, "w", encoding="utf-8") as f:
        f.write(msg)
    print(f"Level {level} ({pts} pts), {len(news)} headlines")
    for r in odds.get("rows", []):
        print(f"  Odds {r['pair']} {r['horizon']}: {r['pct']}% (by {r['deadline']})")
    if odds.get("error"):
        print("  Odds: " + odds["error"])
    for w in why:
        print("  " + w)

    if MODE == "page":
        return

    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            state = json.load(f)
    except Exception:
        state = {}
    last_level = state.get("last_level", "Low")

    wk, last_wk = week_max(odds), state.get("last_week_pct", 0)
    odds_jump = wk >= 50 and wk - last_wk >= 15
    should_post = MODE == "daily" or odds_jump or (
        LEVELS.index(level) >= LEVELS.index("High") and LEVELS.index(level) > LEVELS.index(last_level)
    )
    if not should_post:
        print(f"Check mode: no alert (level {level}, last posted {last_level})")
    elif DRY_RUN:
        print("Dry run: not posting")
    else:
        post(msg)
        print("Posted to Telegram")

    # Remember the level so check-mode only alerts on a rise
    if should_post and not DRY_RUN:
        state["last_level"] = level
        if odds.get("rows"):
            state["last_week_pct"] = wk
    elif MODE == "check" and LEVELS.index(level) < LEVELS.index(last_level):
        state["last_level"] = level  # cooled down: allow a future rise to alert again
    if MODE == "check" and odds.get("rows") and wk < last_wk:
        state["last_week_pct"] = wk  # odds eased: allow a future jump to alert again
    state["updated_utc"] = now.isoformat()
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f)


if __name__ == "__main__":
    main()
