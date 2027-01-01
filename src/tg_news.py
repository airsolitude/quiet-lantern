"""Short civilian-safety signals from a public Telegram news channel's web preview (t.me/s/<channel>).

The channel posts news and forwarded reader messages ("sound of an explosion in <city> 1:32"). From each
message only this is kept: category (explosion, evacuation, airspace, earthquake), city, time. The text
itself is never stored or republished; the page shows a short summary of our own ("Explosion reported in
Mashhad, 01:32"). Every message passes policy.withheld_report first, exactly as feed reports do, so a
message that mentions withheld subjects is dropped whole.

Reader messages are unverified. A city's report counts as corroborated when another source (the report
feed or a headline) places a report of the same kind in the same city within 3 hours (see attack_state.py).

Writes data/tg_reports.json (internal; build_site adds the reports to the map as "Reader reports").
"""
import html
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone

import requests

from places_ir import BY_EN, names
from policy import withheld_report

CHANNEL = os.getenv("TG_NEWS_CHANNEL", "VahidOnline")
URL = "https://t.me/s/" + CHANNEL
LOOKBACK_H = int(os.getenv("TG_NEWS_HOURS", "24"))
MAX_PAGES = 12
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "tg_reports.json")
TEH = timezone(timedelta(hours=3, minutes=30))

# Categories (non-ASCII as escapes). Explosion: enfejar, sedaye enfejar, esabat, hamle havayi, bombaran.
CATS = {
    "explosion": re.compile(r"\u0627\u0646\u0641\u062c\u0627\u0631|\u0627\u0635\u0627\u0628\u062a|\u062d\u0645\u0644\u0647[\s\u200c]*(\u06cc\s*)?\u0647\u0648\u0627\u06cc\u06cc|\u0628\u0645\u0628\u0627\u0631\u0627\u0646|"
                            r"\b(explosions?|blasts?|air ?strikes?|strikes? (on|in|hit))\b", re.I),
    "evacuation": re.compile(r"\u062a\u062e\u0644\u06cc\u0647|\b(evacuat\w*)\b", re.I),
    "airspace": re.compile(r"\u062d\u0631\u06cc\u0645[\s\u200c]*\u0647\u0648\u0627\u06cc\u06cc|\u0644\u063a\u0648[\s\u200c]*(\u062a\u0645\u0627\u0645\u06cc\s*)?\u067e\u0631\u0648\u0627\u0632|\b(airspace|flights? (cancel\w*|suspend\w*))\b", re.I),
    "earthquake": re.compile(r"\u0632\u0644\u0632\u0644\u0647|\u0632\u0645\u06cc\u0646[\s\u200c]*\u0644\u0631\u0632\u0647|\b(earthquake|quake)\b", re.I),
}
# Not about a present event in Iran: anniversaries, other countries, hypotheticals (\u0627\u06af\u0631 = if)
# A long chunk is a news item: kept only when it reports something happening now (minutes ago, right now)
NOW = re.compile(r"\u062f\u0642\u0627\u06cc\u0642\u06cc[\s\u200c]*\u067e\u06cc\u0634|\u0644\u062d\u0638\u0627\u062a\u06cc[\s\u200c]*\u067e\u06cc\u0634|\u0647\u0645[\s\u200c]*\u0627\u06a9\u0646\u0648\u0646|\u0647\u0645\u06cc\u0646[\s\u200c]*\u0627\u0644\u0627\u0646|\u0634\u0646\u06cc\u062f\u0647[\s\u200c]*\u0634\u062f|\u0634\u0646\u06cc\u062f\u0646|\b(minutes ago|just now|were heard|was heard)\b", re.I)
SHORT = 300
NOT_NOW = re.compile(r"\u0633\u0627\u0644\u06af\u0631\u062f|\u0633\u0627\u0644 \u06af\u0630\u0634\u062a\u0647|\u0627\u06af\u0631 |\u062f\u0631 \u0635\u0648\u0631\u062a|\b(anniversary|last year|if)\b", re.I)
PERSIAN_DIGITS = str.maketrans("\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669", "01234567890123456789")
CLOCK = re.compile(r"(?<!\d)([01]?\d|2[0-3])\s*[:.\u066b]\s*([0-5]\d)(?!\d)")
FA = "\u0600-\u06ff"
_NAMES = [(re.compile((r"(?<![%s])" % FA) + re.escape(s) + (r"(?![%s])" % FA) if re.search("[" + FA + "]", s)
                      else r"\b" + re.escape(s) + r"\b", re.I), en) for s, en in names()]


def fetch_page(before=None):
    for attempt in range(3):
        try:
            r = requests.get(URL, params={"before": before} if before else None, timeout=20,
                             headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"})
            r.raise_for_status()
            return r.text
        except Exception as e:
            print(f"fetch failed ({type(e).__name__}), retrying", flush=True)
            time.sleep(3)
    return ""


POST = re.compile(r'data-post="[^"/]+/(\d+)"(.*?)(?=data-post="|\Z)', re.S)


def parse(page):
    out = []
    for m in POST.finditer(page):
        body = m.group(2)
        tx = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', body, re.S)
        dt = re.search(r'<time[^>]*datetime="([^"]+)"', body)
        if not tx or not dt:
            continue
        text = re.sub(r"<br\s*/?>", "\n", tx.group(1))
        text = html.unescape(re.sub(r"<[^>]+>", "", text))
        try:
            t = datetime.fromisoformat(dt.group(1))
        except ValueError:
            continue
        out.append((int(m.group(1)), t.astimezone(timezone.utc), text))
    return out


def chunks(text):
    """A post of forwarded reader messages separates them with blank lines; a news post is one chunk."""
    parts = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    return parts or [text]


def city_of(chunk):
    """The cities a chunk names (English keys), in reading order; longer spellings win overlaps, and a city in
    parentheses right after another ("Abhar (Zanjan)") is a province hint, not a second place."""
    hits = []
    for rx, en in _NAMES:
        for m in rx.finditer(chunk):
            if not any(a < m.end() and m.start() < b for a, b, _ in hits):
                hits.append((m.start(), m.end(), en))
    found = []
    for a, b, en in sorted(hits):
        if found and chunk[max(0, a - 2):a].strip().endswith("("):
            continue
        if en not in found:
            found.append(en)
    return found


def when(chunk, posted):
    """Time the reader gives ("1:34", Tehran time) when it fits the post (up to 8 h before it: reader posts are collected
    over hours), else the post time."""
    m = CLOCK.search(chunk.translate(PERSIAN_DIGITS))
    if m:
        loc = posted.astimezone(TEH)
        cand = loc.replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0, microsecond=0)
        for c in (cand, cand - timedelta(days=1)):
            if timedelta(0) <= loc - c <= timedelta(hours=8) or timedelta(0) <= c - loc <= timedelta(minutes=5):
                return c.astimezone(timezone.utc)
    return posted


def extract(posts, since):
    reps = []
    for pid, posted, text in posts:
        if posted < since:
            continue
        parts = [ch for ch in chunks(text) if not withheld_report(ch) and not NOT_NOW.search(ch)
                 and (len(ch) <= SHORT or NOW.search(ch))]
        # Reader posts are usually about one city: a message without a city takes it when every other message names the same one
        named = {c for ch in parts for c in city_of(ch)}
        only = next(iter(named)) if len(named) == 1 else None
        prev = None
        for ch in parts:
            cat = next((k for k, rx in CATS.items() if rx.search(ch)), None)
            # "...messages about explosions. Among them some from Sanandaj and Kermanshah": a short follow-on takes the kind before it
            cat = cat or (prev if len(ch) <= 160 else None)
            prev = cat
            if not cat:
                continue
            cities = city_of(ch) or ([only] if only and len(ch) <= 160 and len(parts) > 1 else [])
            if not cities or len(cities) > 6:  # a long list of cities is a news round-up, not a report
                continue
            t = when(ch, posted)
            for en in cities:
                reps.append({"cat": cat, "city": en, "t": t.isoformat(timespec="minutes"), "post": pid})
    return reps


def clusters(reps, gap_min=60):
    """One map entry per city, category and hour-long burst: its first and last time and how many messages."""
    out = []
    for r in sorted(reps, key=lambda r: (r["city"], r["cat"], r["t"])):
        c = out[-1] if out else None
        if c and c["city"] == r["city"] and c["cat"] == r["cat"] and \
                datetime.fromisoformat(r["t"]) - datetime.fromisoformat(c["last"]) <= timedelta(minutes=gap_min):
            c["last"] = max(c["last"], r["t"])
            c["n"] += 1
            c["posts"].add(r["post"])
        else:
            out.append({"city": r["city"], "cat": r["cat"], "first": r["t"], "last": r["t"], "n": 1, "posts": {r["post"]}})
    for c in out:
        city = BY_EN[c["city"]]
        c.update(city_fa=city[1], lat=city[2], lon=city[3], province=city[4], messages=len(c.pop("posts")))
    return sorted(out, key=lambda c: c["last"], reverse=True)


def main():
    now = datetime.now(timezone.utc)
    since = now - timedelta(hours=LOOKBACK_H)
    posts, before, ok = [], None, False
    for _ in range(MAX_PAGES):
        page = fetch_page(before)
        got = parse(page)
        if not got:
            break
        ok = True
        posts += got
        oldest = min(got, key=lambda p: p[0])
        if oldest[1] < since:
            break
        before = oldest[0]
    reps = extract(posts, since)
    cl = clusters(reps)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"ok": ok, "fetched_utc": now.isoformat(timespec="seconds"), "posts": len(posts),
                   "clusters": cl}, f, ensure_ascii=False, indent=1)
    print(f"telegram news: {len(posts)} posts, {len(reps)} report lines, {len(cl)} city clusters (ok={ok})")
    for c in cl[:15]:
        print(f"  {c['last']} {c['cat']} {c['city']} x{c['n']}")


if __name__ == "__main__":
    sys.exit(main())
