"""Attacks under way: an observed state, not a prediction.

Active when, within any 3-hour window in the last few hours, explosion or strike reports come from at least
2 independent sources (the report feed, the Telegram news source, each news outlet) or from at least 2 cities.
It stays active while new reports keep arriving and ends by itself 6 hours after the last report.

Inputs: data/active_zones.json (feed), data/tg_reports.json (Telegram news source), data/brief.json (headlines).
Writes data/attack_state.json, published with the page (the scheduler reads it to refresh every 15 minutes).
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

from fmt import parse_ts
from places_ir import BY_EN
from policy import withheld_report, withheld_story
from tg_news import CATS, city_of

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
WINDOW = timedelta(hours=3)
DECAY = timedelta(hours=6)
KIN_LAYERS = {"targets", "newTargets", "strikePoint", "FieldReport", "citizenReport"}
# Headlines: strike words in English, with an Iranian city named in the title
HEAD = re.compile(r"\b(explosions?|blasts?|air ?strikes?|strikes? (on|in|hit)\w*|struck|bomb(ed|ing)|attacks? on)\b", re.I)


def load(name, default):
    try:
        with open(os.path.join(DATA, name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def city_key(name):
    if not name:
        return None
    n = str(name).strip().lower()
    for en in BY_EN:
        if en.lower() == n or n.startswith(en.lower()):
            return en
    c = city_of(str(name))
    return c[0] if c else str(name).strip()


def events(now):
    out = []
    for z in load("active_zones.json", []):
        if z.get("layer") not in KIN_LAYERS or z.get("ship"):
            continue
        txt = " ".join(str(z.get(k) or "") for k in ("description_en", "description_fa"))
        if z.get("layer") in ("FieldReport", "citizenReport") and not CATS["explosion"].search(txt):
            continue  # field reports also cover drones, outages etc.; only explosions and strikes count here
        t = parse_ts(z.get("created_at"))
        city = city_key(z.get("city") or z.get("province"))
        if t and city:
            out.append({"t": t, "city": city, "src": "feed"})
    tg = load("tg_reports.json", {})
    for c in tg.get("clusters") or []:
        if c.get("cat") != "explosion":
            continue
        for k in ("first", "last"):
            t = parse_ts(c.get(k))
            if t:
                out.append({"t": t, "city": c["city"], "src": "tg", "n": c.get("n", 1)})
    for n in (load("brief.json", {}).get("news") or []):
        title = n.get("title") or ""
        if not HEAD.search(title) or withheld_story(title) or withheld_report(title):
            continue
        t = parse_ts(n.get("published_utc"))
        for city in city_of(title):
            if t:
                out.append({"t": t, "city": city, "src": "news:" + (n.get("source") or "?")})
    return [e for e in out if now - timedelta(hours=12) <= e["t"] <= now + timedelta(minutes=10)]


def compute(now=None):
    now = now or datetime.now(timezone.utc)
    ev = sorted(events(now), key=lambda e: e["t"])
    qual = []  # end times of 3-hour windows that meet the rule
    for e in ev:
        w = [x for x in ev if e["t"] - WINDOW <= x["t"] <= e["t"]]
        if len({x["src"] for x in w}) >= 2 or len({x["city"] for x in w}) >= 2:
            qual.append(e["t"])
    last = ev[-1]["t"] if ev else None
    active = bool(qual) and (now - qual[-1] <= WINDOW or (last and now - last <= DECAY and now - qual[-1] <= WINDOW + DECAY))
    st = {"active": bool(active), "computed_utc": now.isoformat(timespec="seconds"), "window_h": 3, "decay_h": 6}
    if active:
        start = min(t for t in qual if now - t <= WINDOW + DECAY) - WINDOW
        rec = [e for e in ev if e["t"] >= start]
        cities = {}
        for e in rec:
            c = cities.setdefault(e["city"], {"en": e["city"], "fa": (BY_EN.get(e["city"]) or (0, e["city"]))[1],
                                              "first": e["t"], "last": e["t"], "src": set(), "n": 0})
            c["n"] += e.get("n", 1)
            c["last"] = max(c["last"], e["t"])
            c["first"] = min(c["first"], e["t"])
            c["src"].add("news" if e["src"].startswith("news:") else e["src"])
        # corroborated cities first, then the ones with most reports, then the latest
        lst = sorted(cities.values(), key=lambda c: (len(c["src"]) >= 2, c["n"], c["last"]), reverse=True)
        st.update(
            since=min(e["t"] for e in rec).isoformat(timespec="minutes"),
            last=max(e["t"] for e in rec).isoformat(timespec="minutes"),
            sources=len({e["src"] for e in rec}),
            cities=[{"en": c["en"], "fa": c["fa"], "last": c["last"].isoformat(timespec="minutes"),
                     "corroborated": len(c["src"]) >= 2} for c in lst],
        )
    return st


def main():
    st = compute()
    with open(os.path.join(DATA, "attack_state.json"), "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    print("attack state:", "ACTIVE" if st["active"] else "not active",
          ", ".join(c["en"] + ("*" if c["corroborated"] else "") for c in st.get("cities", [])), st.get("last", ""))


if __name__ == "__main__":
    sys.exit(main())
