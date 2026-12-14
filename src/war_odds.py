"""Chance that fighting resumes within ~1 week and ~1 month, from Polymarket.

Uses Polymarket's public "ceasefire continues through <date>?" markets for
US-Iran and Israel-Iran. Chance fighting resumes = 1 - price of "Yes".
These are crowd odds from a betting market, not our own guess, and every
number links back to its market. No API key needed.
"""
import re
from datetime import datetime, timedelta, timezone

import requests

API = "https://gamma-api.polymarket.com"
PAIRS = {
    "US–Iran": re.compile(r"\b(US|U\.S\.)\b.*\bIran\b.*ceasefire continues", re.I),
    "Israel–Iran": re.compile(r"\bIsrael\b.*\bIran\b.*ceasefire continues", re.I),
}
PAIRS_FA = {"US–Iran": "آمریکا–ایران", "Israel–Iran": "اسرائیل–ایران"}
HORIZONS = [("week", 7, 4), ("month", 30, 18)]  # (name, days ahead, max distance in days)
MIN_VOLUME = 5000


def _dt(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:
        return None


def _markets():
    seen, out = set(), []
    for q in ("iran ceasefire continues", "israel iran ceasefire", "us iran ceasefire"):
        r = requests.get(f"{API}/public-search",
                         params={"q": q, "limit_per_type": 20, "events_status": "active"}, timeout=20)
        r.raise_for_status()
        for ev in r.json().get("events") or []:
            slug = ev.get("slug")
            if not slug or slug in seen or "ceasefire continues" not in (ev.get("title") or "").lower():
                continue
            seen.add(slug)
            full = requests.get(f"{API}/events", params={"slug": slug}, timeout=20).json()
            for m in (full[0].get("markets") if full else []) or []:
                m["_event_slug"] = slug
                out.append(m)
    return out


def get_odds(now=None):
    """Returns {"rows": [...], "source": url} or {"error": "..."}."""
    now = now or datetime.now(timezone.utc)
    try:
        markets = _markets()
    except Exception as e:
        return {"error": f"Polymarket unavailable: {type(e).__name__}"}

    rows = []
    for pair, rx in PAIRS.items():
        live = []
        for m in markets:
            if m.get("closed") or not rx.search(m.get("question") or ""):
                continue
            end = _dt(m.get("endDate"))
            try:
                yes = float((eval_list(m.get("outcomePrices")) or [None])[0])
                vol = float(m.get("volume") or 0)
            except Exception:
                continue
            if end and end > now and vol >= MIN_VOLUME:
                live.append((end, yes, vol, m))
        for name, days, slack in HORIZONS:
            target = now + timedelta(days=days)
            cands = [c for c in live if abs((c[0] - target).days) <= slack]
            if not cands:
                continue
            # Prefer a deadline at or after the horizon, then the closest one
            end, yes, vol, m = min(cands, key=lambda c: (c[0] < target, abs(c[0] - target)))
            rows.append({
                "pair": pair, "pair_fa": PAIRS_FA[pair], "horizon": name,
                "pct": round((1 - yes) * 100),
                "deadline": (end - timedelta(days=1)).strftime("%b %d, %Y"),
                "question": m.get("question"), "volume": round(vol),
                "url": f"https://polymarket.com/event/{m['_event_slug']}",
            })
    if not rows:
        return {"error": "No matching Polymarket markets with enough volume"}
    return {"rows": rows, "as_of_utc": now.isoformat(), "source": "Polymarket"}


def eval_list(v):
    if isinstance(v, list):
        return v
    import json
    return json.loads(v) if v else []


if __name__ == "__main__":
    import json
    print(json.dumps(get_odds(), indent=2, ensure_ascii=False))
