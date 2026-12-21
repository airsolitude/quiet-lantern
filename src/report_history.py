"""Rolling 8-day history of the reports this project publishes, for the 6-day baseline.

The 24-hour count and the 6-day baseline must count the same thing. The feed keeps
field reports for about a day only, so a baseline read back from the feed comes out
near zero, and its raw items include reports this project never publishes. Both
numbers are therefore taken from one place: the published, filtered reports
(data/active_zones.json), remembered here between runs.

data/report_history.json
  {"since_utc": first moment the history covers,
   "updated_utc": last update,
   "reports": [{"k": short key, "l": category key, "t": created time (UTC ISO)}]}

Only a short hash, the category and the time are kept: no text and no location.
The file is published with the page, and a run without a local copy (a fresh
checkout) continues from the published one.
"""
import hashlib
import json
import os
import time
from datetime import timedelta

import requests

from feed import KINETIC
from fmt import parse_ts

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
PATH = os.path.join(DATA_DIR, "report_history.json")
SITE = "https://airsolitude.github.io/quiet-lantern/data/"
KEEP_DAYS = 8
BASE_DAYS = 6          # baseline window: the 6 days before the last 24 hours
MIN_BASE_DAYS = 3      # below this the baseline is still building and no ratio is given


def _load_json(name):
    try:
        with open(os.path.join(DATA_DIR, name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _published(name, tries=3):
    """The published copy, or None when it does not exist. A short outage is retried, since losing the
    history would put the baseline back to "still building" for three days."""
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


def _key(z):
    raw = "|".join(str(z.get(x)) for x in ("layer", "created_at")) + "|%.4f|%.4f" % (
        float(z.get("lat") or 0), float(z.get("lon") or 0))
    return hashlib.sha1(raw.encode()).hexdigest()[:12]


def update(now):
    """Merge the current published reports into the history and save it. Returns the history."""
    hist = _load_json("report_history.json") or _published("report_history.json") or {}
    reports = {r["k"]: r for r in hist.get("reports", []) if r.get("k")}

    zones, meta = _load_json("active_zones.json"), _load_json("scrape_meta.json")
    if zones is None or meta is None:  # a run that did not fetch reports itself (alert checks)
        zones, meta = _published("active_zones.json"), _published("scrape_meta.json")
    live = bool((meta or {}).get("live")) and isinstance(zones, list)
    if live:
        for z in zones:
            t = parse_ts(z.get("created_at"))
            if t and z.get("layer"):
                reports.setdefault(_key(z), {"k": _key(z), "l": z["layer"], "t": t.isoformat(timespec="seconds")})
        # Coverage starts with the first live run: it sees the 24 hours before it
        since = parse_ts(hist.get("since_utc")) or (now - timedelta(hours=int((meta or {}).get("lookback_hours", 24))))
    else:
        since = parse_ts(hist.get("since_utc"))

    cut = now - timedelta(days=KEEP_DAYS)
    kept = sorted((r for r in reports.values() if (parse_ts(r["t"]) or cut) > cut), key=lambda r: r["t"])
    hist = {"since_utc": since.isoformat(timespec="seconds") if since else None,
            "updated_utc": now.isoformat(timespec="seconds"), "reports": kept}
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(hist, f, separators=(",", ":"))
    return hist


def counts(hist, now):
    """Per-category counts for the last 24 h and the 6 days before, plus the days the baseline covers."""
    day = now - timedelta(hours=24)
    start = now - timedelta(days=1 + BASE_DAYS)
    last24, prior = {}, {}
    for r in (hist or {}).get("reports", []):
        t = parse_ts(r.get("t"))
        if not t or t > now:
            continue
        if t >= day:
            last24[r["l"]] = last24.get(r["l"], 0) + 1
        elif t >= start:
            prior[r["l"]] = prior.get(r["l"], 0) + 1
    since = parse_ts((hist or {}).get("since_utc"))
    covered = 0.0 if not since else max(0.0, min(BASE_DAYS, (day - max(since, start)).total_seconds() / 86400))
    return last24, prior, round(covered, 1)


def kinetic(counts_):
    return sum(v for k, v in counts_.items() if k in KINETIC)
