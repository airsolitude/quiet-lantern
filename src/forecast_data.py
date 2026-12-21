"""Daily inputs for the escalation forecast (src/forecast.py), from free public sources with long histories.

One row per UTC day, read as of 12:00 UTC that day. Every value in a row was public before that moment:
  market odds      Polymarket contracts on strikes between Iran and Israel / the US (price at 12:00 UTC)
  news coverage    GDELT 2.0 DOC API: share of monitored articles about Iran and strikes, days up to yesterday
  news tone        GDELT 2.0 DOC API: average tone of those articles, days up to yesterday
  oil price        Brent spot (FRED DCOILBRENTEU, mirror: github.com/datasets/oil-prices), 7 days old,
                   since the published series runs several days behind

Output: data/forecast_features.json
  {"generated_utc", "sources", "days": [{"d": "2026-01-01", "mkt1", "mkt7", "mkt30", "cov", "tone", "oil"}, ...]}
  mkt*  market-implied chance of a strike within 1 / 7 / 30 days (0-1, null when no comparable contract)
  cov   GDELT article count / all monitored articles that day (raw, per day)
  tone  GDELT average tone that day
  oil   Brent spot that day (USD, null on non-trading days)
Derived features (rolling windows, changes) are computed in forecast.py from these raw daily values.

Usage:
  python src/forecast_data.py            full rebuild from 2023-10-01 (several minutes: ~400 small requests)
  python src/forecast_data.py --update   keep the stored rows, refresh the last 21 days (under a minute)
"""
import csv
import io
import json
import math
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import odds_history as oh  # noqa: E402  (contract history and the deadline interpolation)

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "data" / "forecast_features.json"
PUBLISHED = "https://airsolitude.github.io/quiet-lantern/data/forecast_features.json"
START = datetime(2023, 10, 1, 12, tzinfo=timezone.utc)
UA = {"User-Agent": "quiet-lantern/1.0 (+https://github.com/airsolitude/quiet-lantern)"}

GDELT = "https://api.gdeltproject.org/api/v2/doc/doc"
GDELT_QUERY = "iran (strike OR attack OR missile OR airstrike OR war)"
BRENT = ["https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU",
         "https://raw.githubusercontent.com/datasets/oil-prices/main/data/brent-daily.csv"]

# Contract groups: who strikes whom. (group, regex on the question, sense): sense +1 means Yes = a strike,
# -1 means Yes = calm (ceasefire holds / no strike). Date-bucket contracts ("on June 13?", "when?") are not
# cumulative and are left out, as are contracts about specific sites, invasions or ground entry.
RULES = [
    ("il", r"^Israel strikes Iran (?:by|before|in) (?P<d>[^?]+)\?", 1),
    ("il", r"^(?:Will )?Israel (?:\w+ )?(?:action|response|strike) against Iran (?:by|before|in) (?P<d>[^?]+)\?", 1),
    ("il", r"^(?:Will )?Israel (?:\w+ )?(?:action|response|strike) against Iran (?:today|tomorrow|tonight)", 1),
    ("il", r"^(?:Will )?Israel (?:conduct \w+ action|attack|strike) (?:against )?Iran (?:by|before|in) (?P<d>[^?]+)\?", 1),
    ("il", r"^Israel x Iran ceasefire continues through (?P<d>[^?]+)\?", -1),
    ("us", r"^(?:Another )?U\.?S\.? \w+ action against Iran (?:by|before|in) (?P<d>[^?]+)\?", 1),
    ("us", r"^(?:Will )?(?:the )?U\.?S\.? (?:attack|strikes?) Iran (?:by|before|in) (?P<d>[^?]+)\?", 1),
    ("us", r"^Will the US not strike Iran by (?P<d>[^?]+)\?", -1),
    ("us", r"^Will Trump announce that the US x Iran ceasefire has been broken by (?P<d>[^?]+)\?", 1),
    ("us", r"^Trump announces US x Iran ceasefire (?:end|over) by (?P<d>[^?]+)\?", 1),
    ("us", r"^Will the Iran ceasefire continue through (?P<d>[^?]+)\?", -1),
    ("us", r"^US ceasefire against Iran continues through (?P<d>[^?]+)\?", -1),
    ("us", r"^US x Iran (?:effective )?ceasefire continues through (?P<d>[^?]+)\?", -1),
    ("ir", r"^(?:Another )?Iran (?:ballistic missile )?strike on (?:Israel|US \w+|Qatar) (?:by|before|in|on Nov) ?(?P<d>[^?]*)\?", 1),
    ("ir", r"^(?:Another )?Iran strike on (?:Israel|US \w+|Qatar) today\?", 1),
    ("ir", r"^Iran \w+ (?:response|action against Israel) (?:by|before|in|today|tonight|tomorrow) ?(?P<d>[^?]*)\?", 1),
]
RULES = [(g, re.compile(r, re.I), s) for g, r, s in RULES]
QUERIES = [
    "another iran strike on israel", "another us action against iran", "iran ballistic missile strike on israel",
    "iran ceasefire continues", "iran response", "iran strike on israel", "iran strike on qatar", "iran strike on us",
    "israel action against iran", "israel attack iran", "israel response against iran", "israel strike against iran",
    "israel strikes iran", "israel x iran ceasefire continues", "trump announces us x iran ceasefire",
    "us action against iran", "us attack iran", "us ceasefire against iran", "us next strikes iran", "us not strike iran",
    "us strikes iran", "us x iran ceasefire broken", "us x iran ceasefire continues", "us x iran effective ceasefire",
]
HORIZONS = (1, 7, 30)


def _get(url, params=None, tries=3, timeout=40):
    for i in range(tries):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=timeout)
            if r.status_code == 429:
                time.sleep(6 * (i + 1))
                continue
            r.raise_for_status()
            return r
        except requests.RequestException:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"rate limited: {url}")


# ---------------------------------------------------------------- market odds

def _match(m):
    q = (m.get("question") or "").strip()
    for grp, rx, sense in RULES:
        if not rx.search(q):
            continue
        try:
            vol = float(m.get("volume") or 0)
            tok = json.loads(m.get("clobTokenIds") or "[]")[0]
            end = datetime.fromisoformat((m.get("endDate") or "").replace("Z", "+00:00"))
        except Exception:
            return None
        if vol < oh.MIN_VOLUME:
            return None
        return {"g": grp, "sense": sense, "deadline": end, "token": tok, "q": q,
                "now": None if m.get("closed") else oh._live_price(m)}
    return None


def discover(statuses=("active", "closed")):
    def search(args):
        q, st = args
        out, page = [], 1
        while page <= 4:
            try:
                res = oh._get(f"{oh.GAMMA}/public-search", q=q, limit_per_type=50, events_status=st, page=page) or {}
            except Exception:
                break
            out += [ev.get("slug") for ev in res.get("events") or [] if ev.get("slug")]
            if not (res.get("pagination") or {}).get("hasMore"):
                break
            page += 1
        return out

    def event(slug):
        try:
            full = oh._get(f"{oh.GAMMA}/events", slug=slug) or []
            return (full[0].get("markets") if full else []) or []
        except Exception:
            return []

    with ThreadPoolExecutor(10) as ex:
        slugs = sorted({s for found in ex.map(search, [(q, st) for q in QUERIES for st in statuses]) for s in found})
        found = {}
        for markets in ex.map(event, slugs):
            for x in map(_match, markets):
                if x:
                    found[x["token"]] = x
    return list(found.values())


def market_rows(markets, days, hist, live_last=False):
    """Per day: combined chance of a strike in any direction within 1/7/30 days, 1 - prod(1 - p_group)."""
    out = []
    for di, day in enumerate(days):
        ts = int(day.timestamp())
        per = {h: [] for h in HORIZONS}
        for g in ("il", "us", "ir"):
            pts = []
            for m in markets:
                if m["g"] != g or m["deadline"] <= day:
                    continue
                if live_last and di == len(days) - 1 and m.get("now") is not None:
                    price = m["now"]
                else:
                    price = oh._price_at(hist.get(m["token"], []), ts)
                if price is None:
                    continue
                pts.append((m["deadline"], price if m["sense"] > 0 else 1 - price))
            for h in HORIZONS:
                v = oh.value_at(pts, day, h)
                if v is not None:
                    per[h].append(v / 100)
        row = {}
        for h in HORIZONS:
            row[f"mkt{h}"] = None if not per[h] else round(1 - math.prod(1 - p for p in per[h]), 4)
        out.append(row)
    return out


# ---------------------------------------------------------------- news coverage and tone (GDELT)

def gdelt(mode, start, end, deadline):
    """Daily values from the GDELT DOC timeline API. The API allows one request every 5 seconds and
    answers a faster caller with a short text notice instead of data."""
    params = {"query": GDELT_QUERY, "mode": mode, "format": "csv", "timelinesmooth": 0,
              "startdatetime": start.strftime("%Y%m%d000000"), "enddatetime": end.strftime("%Y%m%d235959")}
    txt = ""
    while time.time() < deadline:
        try:
            r = requests.get(GDELT, params=params, headers=UA, timeout=max(5, min(60, deadline - time.time())))
            txt = r.content.decode("utf-8-sig")
        except requests.RequestException:
            txt = ""
        if txt.startswith("Date,"):
            break
        time.sleep(7)
    if not txt.startswith("Date,"):
        raise RuntimeError("GDELT did not return data in time")
    out = {}
    for row in csv.DictReader(io.StringIO(txt)):
        out.setdefault(row["Date"][:10], {})[row["Series"]] = float(row["Value"])
    return out


def news(start, end, budget=50):
    """Coverage share and tone per day; {} when GDELT does not answer within the time budget (seconds)."""
    deadline = time.time() + budget
    res = {}
    try:
        vol = gdelt("timelinevolraw", start, end, deadline)
        for d, v in vol.items():
            tot, n = v.get("Total Monitored Articles"), v.get("Article Count")
            # A day the monitor barely ran (an outage) is not a reading
            res[d] = {"cov": round(n / tot, 6) if tot and tot >= 500 and n is not None else None}
        time.sleep(6)
        tone = gdelt("timelinetone", start, end, deadline)
        for d, v in tone.items():
            res.setdefault(d, {"cov": None})["tone"] = v.get("Average Tone")
    except Exception as e:
        print("news coverage unavailable:", e)
    return res


# ---------------------------------------------------------------- oil

def brent():
    for url in BRENT:
        try:
            r = _get(url, tries=1, timeout=20)
            rows = list(csv.reader(io.StringIO(r.text)))
            out = {}
            for row in rows[1:]:
                try:
                    out[row[0][:10]] = float(row[1])
                except (ValueError, IndexError):
                    continue
            if len(out) > 100:
                return out, url
        except Exception:
            continue
    return {}, None


# ---------------------------------------------------------------- build

def _days(start, end):
    d, out = start, []
    while d <= end:
        out.append(d)
        d += timedelta(days=1)
    return out


def run(update=False):
    now = datetime.now(timezone.utc)
    last = now.replace(hour=12, minute=0, second=0, microsecond=0)
    if now < last:
        last -= timedelta(days=1)
    prev = None
    if update:
        # The newer of the repository copy and the published one (the published one is updated by every run)
        cands = []
        try:
            cands.append(json.loads(OUT.read_text()))
        except Exception:
            pass
        try:
            cands.append(_get(PUBLISHED, tries=2, timeout=20).json())
        except Exception:
            pass
        cands = [c for c in cands if c.get("days")]
        prev = max(cands, key=lambda c: c["days"][-1]["d"]) if cands else None
    keep = []
    if prev and prev.get("days"):
        cut = (last - timedelta(days=21)).strftime("%Y-%m-%d")
        keep = [r for r in prev["days"] if r["d"] < cut]
    first = datetime.fromisoformat(keep[-1]["d"]).replace(hour=12, tzinfo=timezone.utc) + timedelta(days=1) if keep else START
    days = _days(first, last)

    # News and oil are fetched alongside the market search (GDELT is slow and rate limited)
    side = ThreadPoolExecutor(2)
    f_news = side.submit(news, first - timedelta(days=1), last)
    f_oil = side.submit(brent)
    if keep and prev.get("markets"):
        # Known contracts are kept in the file; only open ones need a search (keeps the weekly run short)
        known = {m["token"]: dict(m, deadline=datetime.fromisoformat(m["deadline"]), now=None) for m in prev["markets"]}
        for m in discover(("active",)):
            known[m["token"]] = m
        markets = list(known.values())
    else:
        markets = discover()
    registry = sorted(({"token": m["token"], "g": m["g"], "sense": m["sense"],
                        "deadline": m["deadline"].isoformat()} for m in markets), key=lambda m: m["deadline"])
    use = [m for m in markets if m["deadline"] > first]
    toks = sorted({m["token"] for m in use})
    with ThreadPoolExecutor(8) as ex:
        hist = dict(zip(toks, ex.map(oh.history, toks)))
        fine = [m["token"] for m in use if m["deadline"] > now - timedelta(days=8)]
        for tok, h in zip(fine, ex.map(lambda t: oh.history(t, "1w"), fine)):
            hist[tok] = sorted(set(hist.get(tok, [])) | set(h))
    mk = market_rows(use, days, hist)
    # The latest reading: open contracts at their current price
    t_now = now.replace(second=0, microsecond=0)
    now_row = dict(market_rows(use, [t_now], hist, live_last=True)[0], t=t_now.isoformat(timespec="minutes"))

    # Strike contracts that jumped in the last 24 hours (a signal for the strike-day detector)
    try:
        import escalation_detect
        jumps = escalation_detect.market_jumps([m for m in use if m["token"] in set(fine)], hist, now)
    except Exception as e:
        print("market jumps unavailable:", e)
        jumps = None

    nw = f_news.result()
    oil, oil_src = f_oil.result()
    side.shutdown()
    old = {r["d"]: r for r in (prev or {}).get("days", [])}
    rows = []
    for day, m in zip(days, mk):
        d = day.strftime("%Y-%m-%d")
        r = {"d": d, **m}
        r.update({"cov": (nw.get(d) or {}).get("cov"), "tone": (nw.get(d) or {}).get("tone"), "oil": oil.get(d)})
        for k, v in (old.get(d) or {}).items():  # a source that failed this time keeps its last reading
            if r.get(k) is None and v is not None:
                r[k] = v
        rows.append(r)
    # Values that arrive late (oil runs days behind): fill gaps in kept rows too
    for r in keep[-60:]:
        if r.get("oil") is None and oil.get(r["d"]) is not None:
            r["oil"] = oil[r["d"]]
    data = {
        "generated_utc": now.isoformat(timespec="minutes"),
        "sources": {"market": "Polymarket (gamma-api, data-api prices-history)",
                    "news": f"GDELT 2.0 DOC API, query: {GDELT_QUERY}", "oil": oil_src},
        "contracts": len(markets),
        "days": keep + rows,
        "now": now_row,
        "markets": registry,
        "jumps": jumps,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, separators=(",", ":")))
    return data


if __name__ == "__main__":
    d = run(update="--update" in sys.argv)
    rows = d["days"]
    print(f"{len(rows)} days {rows[0]['d']}..{rows[-1]['d']}, contracts {d['contracts']}")
    for k in ("mkt1", "mkt7", "mkt30", "cov", "tone", "oil"):
        print(k, sum(r.get(k) is not None for r in rows), "latest", rows[-1].get(k))
