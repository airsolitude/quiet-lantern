"""Automatic strike-day detector for the escalation forecast.

data/forecast_events.csv is the verified list, kept by hand. This module watches the days after it, so the
forecast's state ("quiet" or "active") never goes stale when nobody updates that list.

A strike day is a day with strikes on Iranian territory by a state, or by Iran on another state's territory,
state ships or bases (docs/FORECAST.md). A day is recorded only when at least two independent kinds of
signal agree:

  reports    published field reports on land inside Iran: many reports of explosions or strikes, spread over
             at least 3 provinces, well above the 6-day normal (reports about ships or the sea are left out)
  airspace   airspace notices: 3 or more in 24 hours, or one that closes airspace
  headlines  the news_brief headline feeds: a strike headline from at least 2 independent outlets
             (Reuters, AP, Al Jazeera, BBC, DW; BBC News and BBC Persian count as one outlet)
  market     Polymarket: a strike contract jumps to 85% or more from under 60% a day earlier, well before
             its deadline (or a "no strike" / "truce holds" contract falls the same way). A contract that
             resolves Yes early does this too.

Output: data/events_auto.json (published with the page; a run without a local copy continues from the
published copy, then from the Actions cache)
  {"updated_utc", "checked_through": last Tehran day fully watched, "rule",
   "days": [{"date", "signals": [...], "sources": [...], "confidence": "medium"|"high", "round_start"}],
   "watch": [{"date", "signals": [...]}]   single-signal days of the last 14 days, for transparency only}

Only outlet names, counts and contract groups are stored: no headline text, report text or place names.
"""
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone

import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
OUT = os.path.join(DATA, "events_auto.json")
CACHE = os.path.join(BASE, ".hist-cache")
SITE = "https://airsolitude.github.io/quiet-lantern/data/"
TEHRAN = timezone(timedelta(hours=3, minutes=30))
MIN_SIGNALS = 2
KEEP_DAYS = 400

# ---------------------------------------------------------------- headlines

# Outlet of a headline, from the feed name or the link's domain. Independent outlets only.
OUTLETS = [
    ("Reuters", re.compile(r"reuters", re.I)),
    ("AP", re.compile(r"\bap\b|apnews|associated press", re.I)),
    ("Al Jazeera", re.compile(r"al ?jazeera", re.I)),
    ("BBC", re.compile(r"\bbbc", re.I)),
    ("DW", re.compile(r"\bdw\b|dw\.com|deutsche welle", re.I)),
]

_IRAN_PLACE = (r"(?:iran|tehran|isfahan|esfahan|natanz|fordow|shiraz|tabriz|mashhad|ahvaz|bushehr|bandar abbas|"
               r"kermanshah|qeshm|kharg|chabahar|jask|urmia|karaj|qom|arak|hamadan|ilam|khorramabad|"
               r"iranian (?:territory|soil|city|cities|port|ports|island|islands|nuclear (?:sites?|facilit\w+)|"
               r"oil (?:facilit\w+|terminals?)|refiner\w*|airports?))\b")
_ACTOR = r"(?:israel|israeli|u\.?s\.?|united states|american|washington|pakistan|pakistani|britain|british|us-israeli)"
_HIT = (r"(?:strike[sd]?|struck|airstrikes?|hits?|bomb(?:s|ed|ing)?|attack(?:s|ed)?|pound(?:s|ed)?|"
        r"target(?:s|ed)?|launch(?:es|ed)? (?:strikes|attacks|missiles))")
_ABROAD = (r"(?:israel|tel aviv|haifa|jerusalem|kuwait|bahrain|qatar|doha|uae|emirat\w+|abu dhabi|dubai|saudi\w*|"
           r"riyadh|jordan|iraq|erbil|kurdistan|pakistan|oman|azerbaijan|cyprus|turkey|"
           r"us (?:base|bases|forces|troops|embassy|warship|destroyer|radar|drone)|al udeid|air ?base|warships?|destroyer)")
STRIKE_ON_IRAN = [
    re.compile(rf"\b{_ACTOR}\b[^.:]{{0,45}}?\b{_HIT}\b[^.:]{{0,45}}?\b{_IRAN_PLACE}", re.I),
    re.compile(rf"\b(?:strikes|airstrikes|explosions|blasts|missiles|drones|bombing|(?:israeli|us|u\.s\.|american) (?:strike|attack)s?)\s+"
               rf"(?:on|in|across|over|hit|hits|rock|rocks|shake|shakes|target|targets)\s+(?:\w+\s+){{0,3}}{_IRAN_PLACE}", re.I),
]
STRIKE_BY_IRAN = [
    re.compile(rf"\biran(?:ian)?\b[^.:]{{0,35}}?\b(?:strikes|struck|fires|fired|launches|launched|attacks|attacked|hits|"
               rf"targets|targeted|claims (?:a )?(?:drone |missile )?(?:attack|strike)s?)\b[^.:]{{0,60}}?\b{_ABROAD}", re.I),
    re.compile(rf"\b(?:iranian|iran's) (?:missiles?|drones?|strikes?|attacks?|barrage|(?:drone|missile) (?:attack|strike)s?)\b"
               rf"[^.:]{{0,35}}?\b(?:hit|hits|strike|strikes|struck|target|targets|land|lands|on|at|in)\b[^.:]{{0,35}}?\b{_ABROAD}", re.I),
    re.compile(rf"\b{_ABROAD}\b[^.:]{{0,60}}?\b(?:after|in|by) (?:an? )?iranian (?:drone |missile )?(?:attack|strike)s?\b", re.I),
    re.compile(rf"\b{_ABROAD}\b[^.:]{{0,20}}?\baccuses iran of (?:attack|strik)\w*", re.I),
]
# Threats, analysis, anniversaries, accidents, proxies and other wars are not strike reports.
NOT_EN = re.compile(
    r"\b(?:must|should|would|could|may|might|will|won't|threat\w*|warn\w*|vow\w*|plan\w*|consider\w*|weigh\w*|"
    r"prepar\w*|ready|if|possible|possibly|fears?|risks?|anniversary|after the war|year after|years after|months after|"
    r"since|last year|lessons|inside|how|why|what|analysis|explainer|opinion|commentary|deter\w*|tracking|maps?|"
    r"consent|gas leak|leak|accident\w*|earthquake|wildfire|plot\w*|"
    r"iran-backed|iranian-backed|iran-aligned|proxy|proxies|houthi\w*|hezbollah|hamas|gaza|lebanon|yemen|syria\w*|"
    r"ukrain\w*|russia\w*)\b|\?", re.I)
# "US struck Iranian targets in Iraq": Iran is the target there, not the one striking
IRAN_AS_OBJECT = re.compile(rf"\b{_HIT}\s+(?:\w+\s+){{0,2}}iran", re.I)
# Attacks on commercial shipping are not in the event definition (state ships and bases are)
NOT_SHIPPING = re.compile(r"\b(?:tankers?|ships?|shipping|vessels?|cargo|commercial|merchant|freighters?)\b", re.I)
STRIKE_FA = [
    re.compile(r"(?:حمله|حملات|حملهٔ|بمباران)\s+(?:هوایی\s+|موشکی\s+|پهپادی\s+)?(?:اسرائیل|آمریکا|ایالات متحده|پاکستان)\s+به\s+"
               r"(?:ایران|تهران|اصفهان|شیراز|تبریز|بوشهر|بندرعباس|کرمانشاه|قشم|نطنز|فردو)"),
    re.compile(r"(?:حمله|حملات|حملهٔ)\s+(?:موشکی|پهپادی)\s+ایران\s+به"),
    re.compile(r"(?:اسرائیل|آمریکا|ایالات متحده)\s+(?:به\s+)?(?:ایران|تهران|اصفهان)\s+(?:را\s+)?(?:حمله کرد|بمباران کرد)"),
]
NOT_FA = re.compile(r"تهدید|هشدار|احتمال|ممکن|خواهد|باید|سالگرد|نفتکش|کشتی|غزه|لبنان|یمن|سوریه|حوثی|حزب‌?الله|؟")


def strike_headline(title):
    t = re.sub(r"\s+-\s+[^-]{2,40}$", "", (title or "").strip())  # " - Outlet" suffix
    if any(rx.search(t) for rx in STRIKE_FA) and not NOT_FA.search(t):
        return True
    if NOT_EN.search(t):
        return False
    if any(rx.search(t) for rx in STRIKE_ON_IRAN):
        return True
    return any(rx.search(t) for rx in STRIKE_BY_IRAN) and not NOT_SHIPPING.search(t) and not IRAN_AS_OBJECT.search(t)


def outlet(source, link=""):
    for name, rx in OUTLETS:
        if rx.search(source or "") or rx.search(link or ""):
            return name
    return None


def headline_signal(items):
    """items: [{"title", "source", "link", "published_utc"}]. Fires on strike headlines from 2+ outlets."""
    hits = {}
    for it in items:
        o = outlet(it.get("source"), it.get("link"))
        if o and strike_headline(it.get("title")):
            hits.setdefault(o, []).append(it.get("published_utc"))
    first = min((t for ts in hits.values() for t in ts if t), default=None)
    return {"fired": len(hits) >= 2, "outlets": sorted(hits), "count": sum(map(len, hits.values())), "first": first}


def fetch_headlines(now, hours=24):
    """The same feeds as news_brief, without its republishing filter (nothing here is republished)."""
    import feedparser
    from news_brief import FEEDS, RELEVANT, UA
    out = []
    for name, url, _ in FEEDS:
        try:
            r = requests.get(url, headers={"User-Agent": UA}, timeout=20)
            r.raise_for_status()
            feed = feedparser.parse(r.content)
        except Exception as e:
            print(f"detector: feed {name} failed: {type(e).__name__}")
            continue
        for e in feed.entries:
            t = e.get("published_parsed") or e.get("updated_parsed")
            if not t:
                continue
            when = datetime(*t[:6], tzinfo=timezone.utc)
            if when < now - timedelta(hours=hours) or when > now + timedelta(hours=1):
                continue
            title = (e.get("title") or "").strip()
            if not RELEVANT.search(f"{title} {e.get('summary', '')}"):
                continue
            src = name
            if "news.google" in url:  # Google News items name their outlet in <source>
                src = (e.get("source") or {}).get("title") or name
            out.append({"title": title, "source": src, "link": e.get("link"),
                        "published_utc": when.isoformat(timespec="minutes")})
    return out


# ---------------------------------------------------------------- field reports and airspace notices

_IRAN_BOX = (24.8, 39.9, 44.0, 63.4)  # lat min/max, lon min/max (coarse; provinces checked too)
STRIKE_REPORT = re.compile(r"explosion|blast|strike|struck|airstrike|bombard|impact|hit by|انفجار|حمله|اصابت|بمباران", re.I)
SEA_REPORT = re.compile(r"\b(?:from|toward|towards|in) the (?:direction of the )?sea\b|offshore|off the coast|"
                        r"\bat sea\b|from the sea|سمت دریا|از دریا|در دریا", re.I)


def _in_iran(z):
    try:
        lat, lon = float(z.get("lat")), float(z.get("lon"))
    except (TypeError, ValueError):
        return False
    return _IRAN_BOX[0] <= lat <= _IRAN_BOX[1] and _IRAN_BOX[2] <= lon <= _IRAN_BOX[3] and bool(z.get("province"))


def reports_signal(zones, now, kinetic_base=None):
    """Published field reports of explosions or strikes on land in Iran in the last 24 hours, ship and sea
    reports left out. Fires at max(15, 3x the 6-day mean) reports over 3+ provinces when the baseline is ready,
    and at 30 reports over 4+ provinces while it is still building."""
    from feed import KINETIC, is_ship_report
    from fmt import parse_ts
    n, prov, first = 0, set(), None
    for z in zones or []:
        if z.get("layer") not in KINETIC or is_ship_report(z) or not _in_iran(z):
            continue
        text = f"{z.get('description_en') or ''} {z.get('description_fa') or ''}"
        if not STRIKE_REPORT.search(text) or SEA_REPORT.search(text):
            continue
        t = parse_ts(z.get("created_at"))
        if t is None or t < now - timedelta(hours=24):
            continue
        n += 1
        prov.add(z.get("province"))
        first = t if first is None or t < first else first
    if kinetic_base is not None:
        fired = n >= max(15, 3 * kinetic_base) and len(prov) >= 3
    else:
        fired = n >= 30 and len(prov) >= 4
    return {"fired": fired, "count": n, "provinces": len(prov), "first": first.isoformat(timespec="minutes") if first else None}


CLOSURE = re.compile(r"\bclos(?:ed|ure|es)\b|prohibited for all|no civil|بسته|ممنوع", re.I)


def airspace_signal(zones, now):
    from fmt import parse_ts
    n, closure, first = 0, False, None
    for z in zones or []:
        if z.get("layer") != "notam":
            continue
        t = parse_ts(z.get("created_at"))
        if t is not None and t < now - timedelta(hours=24):
            continue
        n += 1
        closure = closure or bool(CLOSURE.search(f"{z.get('description_en') or ''} {z.get('description_fa') or ''}"))
        if t is not None and (first is None or t < first):
            first = t
    return {"fired": n >= 3 or closure, "count": n, "closure": closure,
            "first": first.isoformat(timespec="minutes") if first else None}


# ---------------------------------------------------------------- market

def market_jumps(markets, hist, now, hi=0.85, lo=0.6, min_left_h=30):
    """Strike contracts whose Yes price reached hi in the last 24 hours from under lo 12 to 48 hours before
    (a "truce holds" / "no strike" contract: the reverse), at least min_left_h hours before the deadline.
    markets: [{"token", "g", "sense", "deadline": datetime}]; hist: {token: [(unix, price), ...]}."""
    t_now = now.timestamp()
    out = []
    for m in markets:
        dl = m["deadline"]
        if isinstance(dl, str):
            dl = datetime.fromisoformat(dl)
        h = hist.get(m["token"]) or []
        if len(h) < 3:
            continue
        for i in range(1, len(h)):
            t, p = h[i]
            if t < t_now - 86400 or t > t_now + 600 or t < h[0][0] + 86400:
                continue
            if (dl.timestamp() - t) < min_left_h * 3600:
                continue
            prev = [pp for tt, pp in h[:i] if 12 * 3600 <= t - tt <= 48 * 3600]
            if not prev:
                continue
            yes, yprev = (p, prev[-1]) if m["sense"] > 0 else (1 - p, 1 - prev[-1])
            if yes >= hi and yprev < lo:
                out.append({"g": m["g"], "from": round(yprev, 2), "to": round(yes, 2),
                            "t": datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="minutes")})
                break
    return out


def market_signal(jumps):
    jumps = jumps or []
    return {"fired": bool(jumps), "groups": sorted({j["g"] for j in jumps}), "count": len(jumps),
            "first": min((j["t"] for j in jumps), default=None)}


# ---------------------------------------------------------------- store

def _load():
    for path in (OUT, os.path.join(CACHE, "events_auto.json")):
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            if d.get("days") is not None:
                return d
        except Exception:
            continue
    return None


def _published():
    for i in range(3):
        try:
            r = requests.get(SITE + "events_auto.json", timeout=15, headers={"Cache-Control": "no-cache"})
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r.json()
        except Exception:
            time.sleep(4 * (i + 1))
    return None


def previous():
    """The newest of the local copy, the published copy and the Actions cache copy."""
    cands = [c for c in (_load(), _published()) if c and c.get("days") is not None]
    return max(cands, key=lambda c: c.get("updated_utc") or "") if cands else None


RULE = ("A strike day is recorded when at least 2 independent signals agree: field reports on land in Iran, "
        "airspace notices, strike headlines from 2+ outlets, a strike contract jump on Polymarket.")


def _day(iso):
    t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return t.astimezone(TEHRAN).date().isoformat()


def record(signals, now, prev=None, known_days=()):
    """Merge this run's signals into the stored list. signals: {name: {"fired", "first", ...}}.
    known_days: strike days from the verified list (for the round-start flag)."""
    prev = prev or {"days": [], "watch": []}
    days = {d["date"]: d for d in prev.get("days") or []}
    watch = {w["date"]: w for w in prev.get("watch") or []}
    fired = {k: v for k, v in signals.items() if v.get("fired")}
    today = now.astimezone(TEHRAN).date().isoformat()
    if fired:
        firsts = [v["first"] for v in fired.values() if v.get("first")]
        day = _day(min(firsts)) if firsts else today
        if len(fired) >= MIN_SIGNALS:
            old = days.get(day) or {}
            srcs = set(old.get("sources") or [])
            for k, v in fired.items():
                if k == "headlines":
                    srcs |= set(v.get("outlets") or [])
                elif k == "market":
                    srcs.add("Polymarket")
                elif k == "reports":
                    srcs.add("field reports")
                elif k == "airspace":
                    srcs.add("airspace notices")
            sig = sorted(set(old.get("signals") or []) | set(fired))
            days[day] = {"date": day, "signals": sig, "sources": sorted(srcs),
                         "confidence": "high" if len(sig) >= 3 else "medium",
                         "detected_utc": old.get("detected_utc") or now.isoformat(timespec="minutes")}
        else:
            old = watch.get(day) or {"date": day, "signals": []}
            watch[day] = {"date": day, "signals": sorted(set(old["signals"]) | set(fired))}
    # Round start: no strike day (verified or detected) in the 7 days before
    allk = set(known_days) | set(days)
    for d, e in days.items():
        t = datetime.fromisoformat(d).date()
        e["round_start"] = not any((t - timedelta(days=k)).isoformat() in allk for k in range(1, 8))
    cut = (now - timedelta(days=KEEP_DAYS)).date().isoformat()
    wcut = (now - timedelta(days=14)).date().isoformat()
    yesterday = (now.astimezone(TEHRAN) - timedelta(days=1)).date().isoformat()
    return {
        "updated_utc": now.isoformat(timespec="minutes"),
        "checked_through": max(prev.get("checked_through") or "", yesterday),
        "rule": RULE,
        "days": sorted((d for d in days.values() if d["date"] >= cut), key=lambda d: d["date"]),
        "watch": sorted((w for w in watch.values() if w["date"] >= wcut and w["date"] not in days), key=lambda w: w["date"]),
        "last_run": {k: {kk: vv for kk, vv in v.items() if kk in ("fired", "count", "outlets", "provinces", "groups", "closure")}
                     for k, v in signals.items()},
    }


def run(now=None, market_jump_list=None, known_days=(), headlines=None):
    """One hourly check. Returns the stored dict (also written to data/events_auto.json).
    Sources that fail are recorded as not fired; the day still counts as watched when at least two
    sources could be read."""
    now = now or datetime.now(timezone.utc)
    zones = None
    try:
        with open(os.path.join(DATA, "active_zones.json"), encoding="utf-8") as f:
            zones = json.load(f)
    except Exception:
        pass
    base = None
    try:
        with open(os.path.join(DATA, "brief.json"), encoding="utf-8") as f:
            ind = (json.load(f).get("indicators") or {})
        if ind.get("base_ready"):
            base = ind.get("kinetic_base")
    except Exception:
        pass
    if headlines is None:
        try:
            headlines = fetch_headlines(now)
        except Exception as e:
            print("detector: headlines unavailable:", e)
            headlines = None
    signals = {
        "reports": reports_signal(zones, now, base) if zones is not None else {"fired": False, "unavailable": True},
        "airspace": airspace_signal(zones, now) if zones is not None else {"fired": False, "unavailable": True},
        "headlines": headline_signal(headlines) if headlines is not None else {"fired": False, "unavailable": True},
        "market": market_signal(market_jump_list) if market_jump_list is not None else {"fired": False, "unavailable": True},
    }
    readable = sum(1 for v in signals.values() if not v.get("unavailable"))
    prev = previous()
    out = record(signals, now, prev, known_days)
    if readable < 2 and prev:  # too little could be read to call the day quiet
        out["checked_through"] = prev.get("checked_through")
    out["last_run"]["readable"] = readable
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    return out
