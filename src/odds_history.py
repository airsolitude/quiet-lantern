"""Daily history of the market-implied chance of hostilities within 7 and 30 days.

Polymarket lists many short-lived contracts with fixed deadlines ("Israel strikes
Iran by January 31?", "US x Iran ceasefire continues through December 15?").
To build one continuous series per pair, each day at 12:00 UTC we:

1. take every comparable contract still open on that day and its price then,
   turned into P(hostilities between now and its deadline):
   strike / ceasefire-broken contracts use the price of Yes,
   ceasefire-continues and "will not strike" contracts use 1 - price of Yes;
2. interpolate between deadlines on log survival (constant hazard between
   deadlines) to read off the value at exactly 7 and 30 days ahead.

Days with no comparable open contract (for example during open conflict, when
strike contracts had resolved) are left empty. Market-implied, not a forecast.

Output: data/odds_history.json
  {"generated_utc", "method", "days": ["2026-01-01", ...],
   "series": {"US–Iran": {"week": [..], "month": [..]}, ...}, "events": [...]}
Values are percentages (0-100, one decimal) or null.

Usage:
  python src/odds_history.py            full rebuild (about 300 small requests)
  python src/odds_history.py --update   reuse the published file, recompute recent days
"""
import json
import math
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

GAMMA = "https://gamma-api.polymarket.com"
HIST = "https://data-api.polymarket.com/v2/prices-history"
PUBLISHED = "https://airsolitude.github.io/quiet-lantern/data/odds_history.json"
OUT = Path(__file__).resolve().parent.parent / "data" / "odds_history.json"
START = datetime(2025, 12, 15, 12, tzinfo=timezone.utc)
MIN_VOLUME = 5000
HORIZONS = {"week": 7, "month": 30}
UA = {"User-Agent": "quiet-lantern/1.0 (+https://github.com/airsolitude/quiet-lantern)"}

# (pair, regex on the question, sense): sense +1 means Yes = hostilities, -1 means Yes = calm
RULES = [
    ("Israel–Iran", r"^Israel strikes Iran by (?P<d>[^?]+)\?", 1),
    ("Israel–Iran", r"^Will Israel conduct military action against Iran by (?P<d>[^?]+)\?", 1),
    ("Israel–Iran", r"^Israel x Iran ceasefire continues through (?P<d>[^?]+)\?", -1),
    ("US–Iran", r"^Will the US not strike Iran by (?P<d>[^?]+)\?", -1),
    ("US–Iran", r"^Will Trump announce that the US x Iran ceasefire has been broken by (?P<d>[^?]+)\?", 1),
    ("US–Iran", r"^Trump announces US x Iran ceasefire (?:end|over) by (?P<d>[^?]+)\?", 1),
    ("US–Iran", r"^Will the Iran ceasefire continue through (?P<d>[^?]+)\?", -1),
    ("US–Iran", r"^US ceasefire against Iran continues through (?P<d>[^?]+)\?", -1),
    ("US–Iran", r"^US x Iran (?:effective )?ceasefire continues through (?P<d>[^?]+)\?", -1),
    ("US–Iran", r"^US military action against Iran (?:by|before) (?P<d>[^?]+)\?", 1),
]
RULES = [(p, re.compile(r, re.I), s) for p, r, s in RULES]
QUERIES = [
    "israel strikes iran", "israel military action against iran", "israel x iran ceasefire continues",
    "us not strike iran", "us next strikes iran", "us x iran ceasefire continues", "iran ceasefire continues",
    "us ceasefire against iran", "us x iran ceasefire broken", "trump announces us x iran ceasefire",
    "us x iran effective ceasefire", "us military action against iran",
]
EVENTS = [
    {"date": "2026-02-28", "en": "US and Israeli strikes on Iran begin", "fa": "آغاز حملات آمریکا و اسرائیل به ایران"},
    {"date": "2026-04-08", "en": "US–Iran ceasefire", "fa": "آتش‌بس آمریکا و ایران"},
]


def _get(url, **params):
    for i in range(3):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=30)
            if r.status_code == 429:
                time.sleep(2 + 2 * i)
                continue
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            if i == 2:
                raise
            time.sleep(1 + i)
    return None


def _deadline(m, text):
    end = m.get("endDate")
    if end:
        try:
            return datetime.fromisoformat(end.replace("Z", "+00:00"))
        except ValueError:
            pass
    # "December 15, 2026" or "May 20" (year from the market's start)
    text = re.sub(r"\s*\(ET\)", "", text).strip()
    year = (m.get("startDate") or m.get("createdAt") or "2026")[:4]
    for fmt, t in (("%B %d, %Y", text), ("%B %d %Y", f"{text} {year}")):
        try:
            return datetime.strptime(t, fmt).replace(tzinfo=timezone.utc) + timedelta(days=1)
        except ValueError:
            continue
    return None


def _match(m):
    q_ = (m.get("question") or "").strip()
    for pair, rx, sense in RULES:
        hit = rx.search(q_)
        if not hit:
            continue
        try:
            vol = float(m.get("volume") or 0)
            tok = json.loads(m.get("clobTokenIds") or "[]")[0]
        except Exception:
            return None
        d = _deadline(m, hit.group("d"))
        if vol >= MIN_VOLUME and d:
            return {"pair": pair, "sense": sense, "deadline": d, "token": tok, "q": q_, "closed": bool(m.get("closed")),
                    "now": None if m.get("closed") else _live_price(m)}
        return None
    return None


def _live_price(m):
    """Current Yes price: bid/ask midpoint when the spread is tight, else the last listed price."""
    try:
        bid, ask = float(m.get("bestBid")), float(m.get("bestAsk"))
        if 0 < bid <= ask < 1 and ask - bid <= 0.1:
            return (bid + ask) / 2
    except (TypeError, ValueError):
        pass
    try:
        return float(json.loads(m.get("outcomePrices") or "[]")[0])
    except Exception:
        return None


def discover(statuses=("active", "closed")):
    def search(args):
        q, st = args
        try:
            res = _get(f"{GAMMA}/public-search", q=q, limit_per_type=50, events_status=st) or {}
            return [ev.get("slug") for ev in res.get("events") or [] if ev.get("slug")]
        except Exception:
            return []

    def event(slug):
        try:
            full = _get(f"{GAMMA}/events", slug=slug) or []
            return (full[0].get("markets") if full else []) or []
        except Exception:
            return []

    with ThreadPoolExecutor(6) as ex:
        slugs = sorted({s for found in ex.map(search, [(q, st) for q in QUERIES for st in statuses]) for s in found})
        out = []
        for markets in ex.map(event, slugs):
            out += [x for x in map(_match, markets) if x]
    return out


def history(token, interval="max"):
    """interval=max returns about two points a day; interval=1w returns minute-level points for the last week."""
    try:
        res = _get(HIST, token_id=token, interval=interval) or {}
        return [(int(p["timestamp"]), float(p["price"])) for p in res.get("data") or []]
    except Exception:
        return []


def _price_at(hist, ts):
    """Latest price at or before ts, if no older than 36 hours.
    The first 24 hours of a contract are skipped: new books open near 0.5 before real trading."""
    if not hist or ts < hist[0][0] + 86400:
        return None
    best = None
    for t, p in hist:
        if t <= ts:
            best = (t, p)
        else:
            break
    if best and ts - best[0] <= 36 * 3600:
        return best[1]
    return None


def value_at(points, t, horizon_days):
    """points: [(deadline, P(hostilities by deadline))] seen at time t. Returns percent or None."""
    target = t + timedelta(days=horizon_days)
    pts = sorted((d, min(max(p, 0.0), 1.0)) for d, p in points if d > t + timedelta(hours=12))
    if not pts:
        return None
    # Later deadlines cannot be less likely: fit a non-decreasing curve (pool adjacent violators),
    # which averages out a single mispriced thin contract instead of letting it lift everything.
    blocks = []  # [sum, count, first_index, last_index]
    for i, (_, p) in enumerate(pts):
        blocks.append([p, 1, i, i])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
            s2, c2, _, l2 = blocks.pop()
            blocks[-1][0] += s2; blocks[-1][1] += c2; blocks[-1][3] = l2
    fit = [0.0] * len(pts)
    for s_, c_, f_, l_ in blocks:
        for i in range(f_, l_ + 1):
            fit[i] = s_ / c_
    mono = [(d, fit[i]) for i, (d, _) in enumerate(pts)]
    def logs(p):
        return math.log(max(1e-6, 1 - p))
    span = lambda d: (d - t).total_seconds() / 86400
    prev = (t, 0.0)
    for d, p in mono:
        if d >= target:
            x0, x1 = span(prev[0]), span(d)
            y0, y1 = logs(prev[1]), logs(p)
            y = y0 + (y1 - y0) * ((horizon_days - x0) / max(1e-9, x1 - x0))
            return round(100 * (1 - math.exp(y)), 1)
        prev = (d, p)
    # Beyond the last deadline: extrapolate its hazard, only if it covers half the horizon
    d, p = mono[-1]
    if span(d) >= horizon_days / 2:
        y = logs(p) * horizon_days / span(d)
        return round(100 * (1 - math.exp(y)), 1)
    return None


def build(markets, days, hist_by_token, live_last=False):
    """live_last: the last entry of days is now, so open contracts use their current price."""
    series = {}
    for pair in sorted({m["pair"] for m in markets}):
        ms = [m for m in markets if m["pair"] == pair]
        out = {h: [] for h in HORIZONS}
        for di, day in enumerate(days):
            ts = int(day.timestamp())
            pts = []
            for m in ms:
                if m["deadline"] <= day:
                    continue
                if live_last and di == len(days) - 1 and m.get("now") is not None:
                    price = m["now"]
                else:
                    price = _price_at(hist_by_token.get(m["token"], []), ts)
                if price is None:
                    continue
                pts.append((m["deadline"], price if m["sense"] > 0 else 1 - price))
            for h, n in HORIZONS.items():
                out[h].append(value_at(pts, day, n))
        series[pair] = out
    return series


def _days(start, end):
    d, out = start, []
    while d <= end:
        out.append(d)
        d += timedelta(days=1)
    return out


def run(update=False):
    now = datetime.now(timezone.utc)
    end = now.replace(minute=0, second=0, microsecond=0)
    days = _days(START, end.replace(hour=12) if end.hour >= 12 else end.replace(hour=12) - timedelta(days=1))
    days.append(now.replace(second=0, microsecond=0))  # latest point: now, using the latest traded prices
    prev = None
    if update:
        try:
            prev = _get(PUBLISHED)
        except Exception:
            prev = None
    if prev and prev.get("days"):
        # Recompute only the last 3 days from currently open and just-closed contracts
        markets = [m for m in discover(("active",)) if m["deadline"] > now - timedelta(days=4)]
        keep = [d for d in prev["days"] if d < (now - timedelta(days=3)).strftime("%Y-%m-%d")]
        recent = [d for d in days if d.strftime("%Y-%m-%d") not in keep]
    else:
        markets = discover()
        keep, recent = [], days
    toks = sorted({m["token"] for m in markets})
    # Recent days need minute-level prices: the coarse full history can be a day and a half behind
    fine = sorted({m["token"] for m in markets if m["deadline"] > now - timedelta(days=4)})
    with ThreadPoolExecutor(8) as ex:
        hist_by_token = dict(zip(toks, ex.map(history, toks))) if not keep else {}
        for tok, h in zip(fine, ex.map(lambda t_: history(t_, "1w"), fine)):
            hist_by_token[tok] = sorted(set(hist_by_token.get(tok, [])) | set(h))
    new = build(markets, recent, hist_by_token, live_last=True)
    labels = keep + [d.strftime("%Y-%m-%dT%H:%MZ") if d is days[-1] else d.strftime("%Y-%m-%d") for d in recent]
    series = {}
    for pair in ("US–Iran", "Israel–Iran"):
        series[pair] = {}
        for h in HORIZONS:
            old = (prev or {}).get("series", {}).get(pair, {}).get(h, []) if keep else []
            series[pair][h] = old[:len(keep)] + new.get(pair, {}).get(h, [None] * len(recent))
    data = {
        "generated_utc": now.isoformat(timespec="minutes"),
        "source": "Polymarket",
        "contracts": len(markets) if not keep else (prev or {}).get("contracts"),
        "method": "Constant-horizon estimate interpolated between Polymarket contract deadlines (log-survival). "
                  "Market-implied, not a forecast.",
        "days": labels, "series": series, "events": EVENTS,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    return data


if __name__ == "__main__":
    d = run(update="--update" in sys.argv)
    for pair, s in d["series"].items():
        w = [v for v in s["week"] if v is not None]
        print(pair, "days:", len(s["week"]), "with data:", len(w), "latest week/month:", s["week"][-1], s["month"][-1])
    print("contracts:", d.get("contracts"))
