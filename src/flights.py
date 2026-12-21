"""Civilian flights over Iran and unusual flights nearby, from adsb.lol (https://www.adsb.lol/).

Flight data: adsb.lol, licensed under the Open Database License (ODbL 1.0). The API needs no key
and allows 500 requests a day per IP; one run makes at most 8 calls (7 area queries and the
state-aircraft list), and only the hourly page run (mode=full) fetches. Visitors' browsers never call
adsb.lol: the result is published as JSON with the page.

Positions come from volunteer receivers. Coverage over Iran is partial, so every count is a lower bound.

data/flight_history.json  (published, counts only)
  {"updated_utc": ..., "hours": [["2026-12-21T13", 31], ...]}   one count per UTC hour, 8 days
data/flights.json  (published, loaded with the Map tab)
  {"fetched_utc", "checked_utc", "delayed", "error", "count", "calls", "unusual": [
     {"cs": callsign, "type": aircraft type, "alt": feet or null, "lat", "lon", "t": last seen (UTC ISO), "why": "emergency"|"state"}]}

A failed or rate-limited run keeps the last data and its time, and marks it delayed.
When the published history can't be fetched, the copy saved to the Actions cache (.hist-cache/) is used.
Run: python src/flights.py          fetch (the hourly mode=full run)
     python src/flights.py --carry  no API calls: keep the published copy (other runs)
"""
import json
import math
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
HIST_PATH = os.path.join(DATA_DIR, "flight_history.json")
NOW_PATH = os.path.join(DATA_DIR, "flights.json")
CACHE_DIR = os.path.join(BASE_DIR, ".hist-cache")  # restored from the Actions cache by the workflow
SITE = "https://airsolitude.github.io/quiet-lantern/data/"
API = "https://api.adsb.lol"
UA = {"User-Agent": "quiet-lantern/1.0 (+https://github.com/airsolitude/quiet-lantern)", "Accept": "application/json"}
KEEP_DAYS = 8
RADIUS_NM = 250
# Seven area queries whose 250 nm circles cover all of Iran (largest gap to a centre: about 430 km of 463)
POINTS = [(37.6, 47.0), (36.9, 53.8), (35.8, 59.6), (32.3, 48.6), (32.2, 55.0), (28.6, 60.6), (27.6, 53.6)]
# Iran's outline, simplified from Natural Earth 1:50m (public domain), as [lat, lon]
IRAN = [[37.34,53.91],[37.47,54.7],[37.78,54.9],[38.05,55.38],[38.08,56.27],[38.25,56.44],[38.22,57.19],[37.97,57.35],[37.83,57.98],[37.67,58.26],[37.68,58.82],[37.51,59.3],[37.25,59.45],[36.96,60.06],[36.64,60.34],[36.64,61.12],[35.51,61.28],[35.27,61.1],[34.86,61.08],[34.52,60.73],[34.32,60.89],[34.31,60.64],[34.09,60.49],[33.64,60.51],[33.51,60.92],[33.06,60.56],[32.25,60.83],[31.5,60.82],[31.38,61.66],[31.29,61.76],[30.91,61.81],[29.86,60.84],[29.37,61.32],[28.79,61.62],[28.55,61.89],[28.41,62.35],[28.24,62.56],[28.24,62.76],[27.27,62.75],[27.25,63.17],[27.15,63.3],[26.67,63.17],[26.56,62.44],[26.36,62.24],[26.23,61.84],[25.75,61.66],[25.2,61.59],[25.1,61.41],[25.28,60.66],[25.44,60.51],[25.31,60.4],[25.48,59.46],[25.42,59.05],[25.55,58.8],[25.65,57.8],[25.79,57.33],[26.8,57.04],[27.09,56.81],[27.19,56.28],[26.98,55.65],[26.77,55.42],[26.79,55.29],[26.51,54.76],[26.7,54.25],[26.73,53.71],[26.94,53.45],[27.32,52.69],[27.62,52.48],[27.82,52.03],[27.91,51.52],[28.13,51.28],[28.73,51.06],[28.87,50.87],[29.06,50.88],[29.15,50.68],[29.42,50.65],[29.92,50.17],[30.2,50.07],[30.03,49.55],[30.33,49.03],[30.41,49.25],[30.47,49.22],[30.51,49.0],[30.06,48.87],[29.96,48.55],[30.04,48.43],[30.29,48.33],[30.47,48.01],[30.99,48.01],[31.0,47.68],[31.4,47.68],[31.79,47.83],[32.42,47.37],[32.47,47.12],[32.93,46.38],[32.96,46.11],[33.23,46.15],[33.42,46.02],[33.97,45.4],[34.22,45.54],[34.42,45.44],[34.58,45.5],[34.57,45.64],[34.8,45.68],[35.13,46.13],[35.61,46.0],[35.77,46.27],[35.82,45.78],[36.02,45.36],[36.36,45.24],[36.47,45.05],[37.14,44.77],[37.29,44.79],[37.44,44.57],[37.71,44.59],[37.91,44.21],[38.33,44.45],[38.39,44.3],[38.84,44.27],[39.38,44.02],[39.42,44.39],[39.67,44.46],[39.77,44.59],[39.01,45.48],[38.87,46.17],[38.9,46.55],[39.42,47.34],[39.68,48.0],[39.4,48.32],[39.24,48.1],[39.02,48.29],[38.85,48.0],[38.41,48.59],[38.44,48.87],[37.67,49.08],[37.52,49.37],[37.41,50.13],[37.01,50.53],[36.74,51.12],[36.62,52.19],[36.93,53.77],[36.93,53.92],[36.85,53.68],[36.82,53.97],[36.9,54.02],[37.34,53.91]]
# Iran's bounding box plus about 150 km
NEAR = (25.06 - 1.35, 39.77 + 1.35, 44.02 - 1.75, 63.3 + 1.75)
EMERGENCY_SQUAWKS = {"7500", "7600", "7700"}
STALE_S = 120  # positions older than this are not counted


def inside_iran(lat, lon):
    c, n = False, len(IRAN)
    for i in range(n):
        a, b = IRAN[i], IRAN[i - 1]
        if (a[0] > lat) != (b[0] > lat) and lon < (b[1] - a[1]) * (lat - a[0]) / (b[0] - a[0]) + a[1]:
            c = not c
    return c


def near_iran(lat, lon):
    return NEAR[0] <= lat <= NEAR[1] and NEAR[2] <= lon <= NEAR[3]


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _published(name, tries=3):
    for i in range(tries):
        try:
            r = requests.get(SITE + name, timeout=15, headers={"Cache-Control": "no-cache"})
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r.json()
        except Exception:
            if i < tries - 1:
                time.sleep(5 * (i + 1))
    return None


def _cached(name):
    """The copy a previous workflow run saved to the Actions cache, used when the published one can't be fetched."""
    return _read(os.path.join(CACHE_DIR, name))


def _save(path, obj):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


class RateLimited(Exception):
    pass


def _get(session, path):
    r = session.get(API + path, timeout=30)
    if r.status_code == 429:
        raise RateLimited(r.headers.get("retry-after") or "")
    r.raise_for_status()
    return r.json()


def _airborne(a):
    return a.get("lat") is not None and a.get("lon") is not None and a.get("alt_baro") != "ground"


def _seen(a, now_ms):
    s = a.get("seen_pos", a.get("seen")) or 0
    return datetime.fromtimestamp(now_ms / 1000 - float(s), timezone.utc)


def _entry(a, why, now_ms):
    alt = a.get("alt_baro") if isinstance(a.get("alt_baro"), int) else a.get("alt_geom")
    return {"cs": (a.get("flight") or "").strip() or None, "type": a.get("t") or None,
            "alt": alt if isinstance(alt, int) else None,
            "lat": round(float(a["lat"]), 3), "lon": round(float(a["lon"]), 3),
            "t": _seen(a, now_ms).isoformat(timespec="seconds"), "why": why}


def fetch():
    """All calls of one run. Returns (count over Iran, unusual list, calls). Raises on any failure, so a
    partial sweep never records a count that looks like a drop."""
    s = requests.Session()
    s.headers.update(UA)
    calls, seen, unusual = 0, {}, {}
    for lat, lon in POINTS:
        d = _get(s, f"/v2/point/{lat}/{lon}/{RADIUS_NM}")
        calls += 1
        now_ms = d.get("now") or time.time() * 1000
        for a in d.get("ac") or []:
            if not _airborne(a) or not a.get("hex"):
                continue
            if float(a.get("seen_pos", a.get("seen")) or 0) <= STALE_S and inside_iran(a["lat"], a["lon"]):
                seen[a["hex"]] = 1
            sq, em = str(a.get("squawk") or ""), (a.get("emergency") or "none")
            if near_iran(a["lat"], a["lon"]) and (sq in EMERGENCY_SQUAWKS or em != "none"):
                unusual[a["hex"]] = _entry(a, "emergency", now_ms)
            elif near_iran(a["lat"], a["lon"]) and (a.get("dbFlags") or 0) & 1:
                unusual.setdefault(a["hex"], _entry(a, "state", now_ms))
        time.sleep(1.5)
    d = _get(s, "/v2/mil")
    calls += 1
    now_ms = d.get("now") or time.time() * 1000
    for a in d.get("ac") or []:
        if a.get("hex") and _airborne(a) and near_iran(a["lat"], a["lon"]):
            unusual.setdefault(a["hex"], _entry(a, "state", now_ms))
    rows = sorted(unusual.values(), key=lambda x: x["t"], reverse=True)
    rows.sort(key=lambda x: x["why"] != "emergency")  # emergency codes first, then newest
    return len(seen), rows, calls


def _hour(t):
    return t.strftime("%Y-%m-%dT%H")


def record(hist, now, count):
    hours = {h: n for h, n in (hist or {}).get("hours", []) if isinstance(n, int)}
    hours[_hour(now)] = count
    cut = _hour(now - timedelta(days=KEEP_DAYS))
    kept = sorted((h, n) for h, n in hours.items() if h > cut)
    return {"updated_utc": now.isoformat(timespec="seconds"), "hours": [list(x) for x in kept]}


def summary(hist, cur, now=None):
    """Latest count and its baseline: the mean at the same UTC hour on up to 7 previous days, given once
    3 such days exist. Used by build_site.py for the Overview row and the airspace signal."""
    now = now or datetime.now(timezone.utc)
    hours = dict((h, n) for h, n in (hist or {}).get("hours", []))
    if not hours or not cur or cur.get("count") is None or not cur.get("fetched_utc"):
        return None
    t = datetime.fromisoformat(cur["fetched_utc"])
    val = cur["count"]
    prev = [hours[k] for k in (_hour(t - timedelta(days=d)) for d in range(1, 8)) if k in hours]
    ready = len(prev) >= 3
    base = round(sum(prev) / len(prev), 1) if ready else None
    ratio = round(val / base, 2) if ready and base else None
    age_h = (now - t).total_seconds() / 3600
    return {"value": val, "base": base, "ratio": ratio, "ready": ready, "base_days": len(prev),
            "t": cur["fetched_utc"], "delayed": bool(cur.get("delayed")) or age_h > 2,
            "drop": bool(ready and base and base >= 5 and val <= 0.5 * base)}


def main(argv):
    now = datetime.now(timezone.utc).replace(microsecond=0)
    cur = _read(NOW_PATH) or _published("flights.json")
    hist = _read(HIST_PATH) or _published("flight_history.json") or _cached("flight_history.json")
    if "--carry" in argv:
        # No API calls: publish the last fetched data unchanged (its own time shows how old it is)
        if cur:
            _save(NOW_PATH, cur)
        if hist:
            _save(HIST_PATH, hist)
        print("flights: carried the last data" + (f" from {cur.get('fetched_utc')}" if cur else " (none yet)"))
        return 0
    try:
        count, rows, calls = fetch()
    except Exception as e:
        why = "rate limited" if isinstance(e, RateLimited) else type(e).__name__
        cur = dict(cur or {"fetched_utc": None, "count": None, "unusual": []}, delayed=True, error=why,
                   checked_utc=now.isoformat(timespec="seconds"))
        _save(NOW_PATH, cur)
        if hist:
            _save(HIST_PATH, hist)
        print(f"flights: adsb.lol unavailable ({why}); kept the data from {cur.get('fetched_utc')}")
        return 0
    cur = {"fetched_utc": now.isoformat(timespec="seconds"), "checked_utc": now.isoformat(timespec="seconds"),
           "delayed": False, "error": None, "count": count, "calls": calls, "unusual": rows}
    _save(NOW_PATH, cur)
    _save(HIST_PATH, record(hist, now, count))
    print(f"flights: {count} airborne over Iran, {len(rows)} unusual nearby, {calls} API calls")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
