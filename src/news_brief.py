"""Daily situation brief and threshold alerts, posted to Telegram.

Escalation level is NOT a prediction. It is a transparent score comparing the
last 24h of published location reports with the previous 6-day average of the same
(data/report_history.json; "baseline still building" until 3 days are recorded), plus how often
trusted outlets are reporting escalation vs. de-escalation. Every input is shown
in the post so readers can judge it themselves.

BRIEF_MODE=daily  -> always post the full brief
BRIEF_MODE=check  -> post an immediate alert only on a change since the last check: level rises to
                     High/Severe, a new evacuation notice, 3+ airspace notices, a kinetic surge
                     (3x the 6-day mean and 20+ reports), or market 7-day odds up 15+ points to 35%+.
                     Each kind repeats at most every 6 hours. No AI call unless it posts.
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

from fmt import TEHRAN as _T, fa_num, parse_ts
from report_text import (pct_en, LEVEL_FA, ODDS_NOTE, ODDS_NOTE_FA, e, footer, header,
                         indicators_fa, odds_inline, odds_inline_fa, odds_table)
from ai_digest import digest
from statements import fetch_statements, pick as pick_statements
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
    ("DW", "https://rss.dw.com/rdf/rss-en-world", False),
]

# Iran-specific only: Gaza/Yemen/Europe stories shouldn't move Iran's level
RELEVANT = re.compile(r"\b(iran\w*|tehran|irgc|hormuz|khamenei|isfahan|natanz|fordow|bandar abbas)\b|\u0627\u06cc\u0631\u0627\u0646|\u062a\u0647\u0631\u0627\u0646|\u0633\u067e\u0627\u0647|\u0647\u0631\u0645\u0632|\u062e\u0627\u0645\u0646\u0647", re.I)
ESCALATION = re.compile(
    r"\b(strike[sd]?|airstrike[s]?|missile[s]?|drone attack|attack(ed|s)?|bomb(ed|ing)?|explosion[s]?|evacuat\w+|"
    r"retaliat\w+|ultimatum|mobiliz\w+|carrier strike|deploy\w*|airspace (closed|closure)|war)\b"
    r"|حمله|موشک|پهپاد|انفجار|تخلیه|بمباران|تلافی|جنگ",
    re.I,
)
DEESCALATION = re.compile(r"\b(ceasefire|truce|talks|negotiat\w+|de-?escalat\w+|diplomac\w+|agreement)\b|آتش.?بس|مذاکره|توافق", re.I)

from feed import KINETIC
from policy import withheld_story
import report_history
LEVELS = ["Low", "Elevated", "High", "Severe"]
LEVELS_FA = {"Low": "پایین", "Elevated": "افزایش‌یافته", "High": "بالا", "Severe": "بحرانی"}


def _ts(v):
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None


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
            if withheld_story(text):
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
def score(last24, prior, news, base_days=report_history.BASE_DAYS):
    """last24 and prior count the same published reports (report_history). prior spans base_days days.
    With under MIN_BASE_DAYS of history the baseline is still building: no ratio is given and kinetic
    reports alone add at most one point, so they cannot lift the level past Elevated."""
    kin24 = sum(v for k, v in last24.items() if k in KINETIC)
    ready = base_days >= report_history.MIN_BASE_DAYS
    kin_base = sum(v for k, v in prior.items() if k in KINETIC) / base_days if ready else 0.0
    evac24 = last24.get("evacArea", 0)
    notam24 = last24.get("notam", 0)
    esc = sum(1 for n in news if n["escalation"])
    deesc = sum(1 for n in news if n["deescalation"])
    ratio = (kin24 + 1) / (kin_base + 1) if ready else None

    pts, why = 0, []
    if ready:
        if ratio >= 3:
            pts += 2
        elif ratio >= 1.5:
            pts += 1
        why.append(f"Kinetic reports (attack, strike, field): {kin24} in 24h; 6-day mean {kin_base:.0f}/day ({ratio:.1f}x)")
    else:
        if kin24 >= 10:
            pts += 1
        why.append(f"Kinetic reports (attack, strike, field): {kin24} in 24h; baseline still building "
                   f"({base_days:.1f} of {report_history.BASE_DAYS} days)")
    if evac24:
        pts += 2
    why.append(f"Evacuation notices: {evac24}")
    if notam24:
        pts += 1
    why.append(f"Airspace notices: {notam24}")
    if esc >= 15:
        pts += 2
    elif esc >= 5:
        pts += 1
    if deesc >= 5 and deesc > esc / 2:
        pts -= 1
    why.append(f"Headline tone: {esc} escalatory, {deesc} de-escalatory (of {len(news)})")

    level = LEVELS[0 if pts <= 1 else 1 if pts <= 3 else 2 if pts <= 5 else 3]
    ind = {"kinetic24": kin24, "kinetic_base": round(kin_base, 1) if ready else None,
           "ratio": round(ratio, 2) if ready else None, "base_days": base_days, "base_ready": ready,
           "evac24": evac24, "notam24": notam24, "esc": esc, "deesc": deesc, "headlines": len(news)}
    return level, max(pts, 0), why, ind


def kin_vs_base(ind, short=False):
    if not ind.get("ratio"):
        return "baseline still building"
    if short:
        return f"6-day mean {ind['kinetic_base']:.0f}/day, {ind['ratio']:.1f}x"
    return f"{ind['ratio']:.1f}x the 6-day mean"


def week_max(odds):
    return max([r["pct"] for r in odds.get("rows", []) if r["horizon"] == "week"] or [0])


def build_message(level, ind, news, now, odds, trigger=None, max_news=8, statements=None, max_st=8, ai=None):
    title = "Quiet Lantern | Threshold alert" if trigger else "Quiet Lantern | Daily situation brief"
    lines = header(title, now) + ["Reporting window: previous 24 hours", ""]
    if trigger:
        lines += [f"<b>Trigger:</b> {e(trigger)}", ""]

    # Summary
    summary = (f"Ground activity {level}: {ind['kinetic24']} kinetic reports "
               f"({kin_vs_base(ind)}), {ind['evac24']} evacuation notices, "
               f"{ind['notam24']} airspace notices.")
    lead = odds_inline(odds)
    if lead:
        summary += f" Market-implied probability of renewed hostilities: {lead}."
    lines += ["<b>Summary</b>", e(summary), ""]

    # AI-assisted key developments (optional; every point cites its source items)
    pts = (ai or {}).get("points") or []
    if pts:
        lines.append("<b>Key developments</b>")
        for i, p in enumerate(pts, 1):
            refs = " ".join(f'<a href="{e(x["link"] or "")}">[{e(x["source"].split(" (")[0])}]</a>' for x in p["sources"][:3])
            lines.append(f"{i}. {e(p['en'])} {refs}")
        lines += ["<i>AI-assisted synthesis of the cited items only; claims remain those of their sources.</i>", ""]

    # Probabilities
    lines.append("<b>Market-implied probability of renewed hostilities</b>")
    table = odds_table(odds)
    if table:
        lines += [table, f"<i>{e(ODDS_NOTE)} Date shown is contract resolution.</i>", ""]
    else:
        lines += [f"Unavailable this cycle ({e(odds.get('error', 'no data'))}).", ""]

    # Indicators
    rows = [
        f"{'Activity level':<20}{level}",
        f"{'Kinetic reports':<20}{ind['kinetic24']}  ({kin_vs_base(ind, short=True)})",
        f"{'Evacuation notices':<20}{ind['evac24']}",
        f"{'Airspace notices':<20}{ind['notam24']}",
        f"{'Headline tone':<20}{ind['esc']} escalatory, {ind['deesc']} de-escalatory (of {ind['headlines']})",
    ]
    lines += ["<b>Ground indicators</b>", "<pre>" + e("\n".join(rows)) + "</pre>", ""]

    # Reporting
    picks = [n for n in news if n["escalation"]][:6] + [n for n in news if not n["escalation"]][:2]
    lines.append("<b>Key reporting</b>")
    if picks:
        for i, n in enumerate(picks[:max_news], 1):
            t = parse_ts(n.get("published_utc"))
            when = t.astimezone(_T).strftime("%H:%M") if t else ""
            lines.append(f'{i}. <a href="{e(n["link"] or "")}">{e(n["title"])}</a>  ({e(n["source"])}, {when} IRST)')
    else:
        lines.append("No Iran-related reporting in the window.")
    lines.append("")

    # Statements and OSINT
    st = pick_statements(statements or [], max_st)
    lines.append("<b>Statements and OSINT</b>")
    if st:
        tags = {"official": "Official", "osint": "OSINT", "state_media": "Party media"}
        for n in st:
            t = parse_ts(n.get("published_utc"))
            when = t.astimezone(_T).strftime("%H:%M" if now - t < timedelta(hours=24) else "%d %b %H:%M") if t else ""
            lines.append(f'[{tags[n["kind"]]}] <b>{e(n["source"])}</b> ({e(n["affil"])}), {when} IRST')
            lines.append(f'<a href="{e(n["link"] or "")}">{e(n["point"])}</a>')
        lines.append("<i>Key points are the lead text of each post, unedited. Claims are the source's own and "
                     "unverified; party media reflects that party's position.</i>")
    else:
        lines.append("No conflict-relevant statements or OSINT posts in the window.")
    lines.append("")

    # Persian summary
    lines.append("<b>خلاصه</b>")
    lines.append(e(indicators_fa(level, ind)))
    fa_pts = [p["fa"] for p in pts if p.get("fa")]
    if fa_pts:
        lines.append("<b>تحولات کلیدی</b>")
        lines += [e(f"{fa_num(i)}. {x}") for i, x in enumerate(fa_pts, 1)]
    fa_odds = odds_inline_fa(odds)
    if fa_odds:
        lines.append(e(f"احتمال ازسرگیری درگیری بر اساس بازار: {fa_odds}."))
        lines.append(f"<i>{e(ODDS_NOTE_FA)}</i>")
    if statements:
        c = {k: sum(1 for x in statements if x["kind"] == k) for k in ("official", "osint", "state_media")}
        lines.append(e(f"بیانیه‌ها و اوسینت: {fa_num(len(statements))} مورد مرتبط "
                       f"({fa_num(c['official'])} رسمی، {fa_num(c['osint'])} اوسینت، "
                       f"{fa_num(c['state_media'])} رسانه وابسته به طرفین). ادعاها تأییدنشده‌اند."))
    lines.append("")

    lines.append("<i>Sources: location reports from citizens and field sources (largely unverified); Al Jazeera, BBC, Reuters, AP, "
                 "DW; official channels (US, Russia, UK, UN, IAEA); Iranian and Israeli party "
                 "media; OSINT accounts (CTP-ISW, ISW, Bellingcat, GeoConfirmed, OSINTdefender and others); "
                 "Polymarket. The activity level is a rule-based indicator, not a prediction.</i>")
    lines += footer()
    msg = "\n".join(lines)
    # Telegram counts the 4096-character limit after HTML entities are parsed
    if len(html.unescape(re.sub(r"<[^>]+>", "", msg))) > 4096:  # Telegram limit: trim headlines to 4, then statements, then headlines again
        if max_news > 4:
            return build_message(level, ind, news, now, odds, trigger, max_news - 1, statements, max_st, ai)
        if max_st > 3:
            return build_message(level, ind, news, now, odds, trigger, max_news, statements, max_st - 1, ai)
        if max_news > 0:
            return build_message(level, ind, news, now, odds, trigger, max_news - 1, statements, max_st, ai)
        if max_st > 0:
            return build_message(level, ind, news, now, odds, trigger, max_news, statements, max_st - 1, ai)
    return msg


TG_LIMIT = 4096


def visible_len(text):
    """Length Telegram checks: text after HTML tags are removed and entities parsed."""
    return len(html.unescape(re.sub(r"<[^>]+>", "", text)))


def split_message(msg, limit=TG_LIMIT):
    """Split on line breaks so each part stays under the limit. Every line closes its own
    HTML tags, so parts stay valid. A single line longer than the limit is cut as plain text."""
    parts, cur = [], []
    for line in msg.split("\n"):
        if visible_len(line) > limit:
            line = html.escape(html.unescape(re.sub(r"<[^>]+>", "", line))[: limit - 1] + "…", quote=False)
        cand = "\n".join(cur + [line])
        if cur and visible_len(cand) > limit:
            parts.append("\n".join(cur).strip("\n"))
            cur = [line]
        else:
            cur.append(line)
    if cur:
        parts.append("\n".join(cur).strip("\n"))
    return [x for x in parts if x.strip()]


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
    parts = split_message(msg) if visible_len(msg) > TG_LIMIT else [msg]
    if len(parts) > 1:
        print(f"Brief over Telegram's {TG_LIMIT}-character limit; sending in {len(parts)} parts")
    for part in parts:
        try:
            r = requests.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                data={"chat_id": chat, "text": part, "parse_mode": "HTML", "disable_web_page_preview": "true"},
                timeout=30,
            )
            r.raise_for_status()
        except Exception as e:
            print(f"Telegram post failed: {tg_reason(e)}")
            sys.exit(1)


def main():
    now = datetime.now(timezone.utc)
    os.makedirs(DATA_DIR, exist_ok=True)
    hist = report_history.update(now)
    last24, prior, base_days = report_history.counts(hist, now)
    news = fetch_news(now)
    level, pts, why, ind = score(last24, prior, news, base_days)
    odds = get_odds(now)
    try:
        statements, st_status = fetch_statements(now)
    except Exception as ex:
        print(f"Statements unavailable: {type(ex).__name__}")
        statements, st_status = [], {}

    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            state = json.load(f)
    except Exception:
        state = {}
    triggers = alert_triggers(level, ind, odds, state, now) if MODE == "check" else []
    should_post = MODE == "daily" or bool(triggers)

    # The AI digest runs only when its result is used (page build, daily brief, or an alert),
    # so frequent checks stay within the free model quota
    ai = digest(news, statements) if (MODE != "check" or should_post) else {"points": [], "error": "skipped on check"}
    msg = build_message(level, ind, news, now, odds, statements=statements, ai=ai, max_st=5 if ai.get("points") else 8)

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({"level": level, "points": pts, "why": why, "indicators": ind, "reports_last24": last24,
                   "reports_prior6d": prior, "news": news, "statements": statements,
                   "statement_sources": st_status, "ai": ai, "odds": odds, "generated_utc": now.isoformat()}, f,
                  indent=2, ensure_ascii=False)
    with open(OUT_TXT, "w", encoding="utf-8") as f:
        f.write(msg)
    print(f"Level {level} ({pts} pts), {len(news)} headlines, {len(statements)} statements/OSINT posts")
    print(f"  AI digest: {len(ai['points'])} points via {ai['model']}" if ai.get("points") else f"  AI digest: off ({ai.get('error')})")
    for k, v in st_status.items():
        print(f"  Source {k}: {v}")
    for r in odds.get("rows", []):
        print(f"  Odds {r['pair']} {r['horizon']}: {r['pct']}% (by {r['deadline']})")
    if odds.get("error"):
        print("  Odds: " + odds["error"])
    for w in why:
        print("  " + w)

    if MODE == "page":
        return

    if not should_post:
        print(f"Check mode: no alert (level {level})")
    elif DRY_RUN:
        print("Dry run: not posting" + (" | would alert: " + "; ".join(m for _, m in triggers) if triggers else ""))
        if ai.get("points"):
            print("---- AI KEY DEVELOPMENTS (dry-run preview) ----")
            for i, p in enumerate(ai["points"], 1):
                print(f"{i}. {p['en']}  <- " + ", ".join(x["source"] for x in p["sources"]))
                print(f"   FA: {p['fa']}")
    else:
        if triggers:
            msg = build_message(level, ind, news, now, odds, trigger="; ".join(m for _, m in triggers), statements=statements, ai=ai,
                                max_st=5 if ai.get("points") else 8)
        post(msg)
        print("Posted to Telegram")

    if not DRY_RUN:
        remember(state, level, ind, odds, now, posted=should_post, alerted=triggers)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f)


COOLDOWN_H = 6  # the same kind of alert is not repeated within this many hours


def _cool(state, key, now):
    t = (state.get("alerted") or {}).get(key)
    if not t:
        return True
    try:
        return now - datetime.fromisoformat(t) >= timedelta(hours=COOLDOWN_H)
    except ValueError:
        return True


def alert_triggers(level, ind, odds, state, now):
    """Immediate alerts between daily posts. Each needs a change since the last check, so a
    standing condition does not post again. Keys missing from the state (first run) never alert."""
    out = []
    if "last_level" in state:
        last = state["last_level"]
        if LEVELS.index(level) >= LEVELS.index("High") and LEVELS.index(level) > LEVELS.index(last):
            out.append(("level", f"Ground activity level rose from {last} to {level}"))
    ev, last_ev = ind.get("evac24", 0), state.get("last_evac")
    if last_ev is not None and ev > last_ev:
        out.append(("evac", f"New evacuation notice ({ev} in the last 24 h)"))
    nt, last_nt = ind.get("notam24", 0), state.get("last_notam")
    if last_nt is not None and nt >= 3 and nt > last_nt:
        out.append(("airspace", f"Airspace notices over Iran: {nt} in the last 24 h"))
    k, base, ratio = ind.get("kinetic24", 0), ind.get("kinetic_base") or 0, ind.get("ratio") or 1
    surge = ratio >= 3 and k >= 20
    if "last_kin_surge" in state and surge and not state["last_kin_surge"]:
        out.append(("kinetic", f"Kinetic reports surged to {k} in 24 h (6-day mean {base:.0f}/day)"))
    if odds.get("rows") and "last_week_pct" in state:
        wk, last_wk = week_max(odds), state["last_week_pct"]
        if wk - last_wk >= 15 and wk >= 35:
            out.append(("odds", f"Market-implied 7-day probability of renewed hostilities at {pct_en(wk)} "
                                f"(+{wk - last_wk} points since the last post)"))
    return [(key, msg) for key, msg in out if _cool(state, key, now)]


def remember(state, level, ind, odds, now, posted, alerted):
    if posted:
        state["last_level"] = level
        if odds.get("rows"):
            state["last_week_pct"] = week_max(odds)
        state["last_post_utc"] = now.isoformat()
    else:
        last = state.get("last_level")
        if last is None or LEVELS.index(level) < LEVELS.index(last):
            state["last_level"] = level  # cooled down: a future rise can alert again
        if odds.get("rows") and ("last_week_pct" not in state or week_max(odds) < state["last_week_pct"]):
            state["last_week_pct"] = week_max(odds)
    for key, _ in alerted:
        state.setdefault("alerted", {})[key] = now.isoformat()
    state["last_evac"] = ind.get("evac24", 0)
    state["last_notam"] = ind.get("notam24", 0)
    state["last_kin_surge"] = bool((ind.get("ratio") or 1) >= 3 and ind.get("kinetic24", 0) >= 20)
    state["updated_utc"] = now.isoformat()


if __name__ == "__main__":
    main()
