"""Shared text for Telegram output. Plain, technical, no emojis.

Used by news_brief.py (daily brief / threshold alerts) and
broadcast_telegram.py (hourly map update captions).
"""
import html

from fmt import CHANNEL, DASHBOARD, fa_num, stamp

LEVEL_FA = {"Low": "پایین", "Elevated": "افزایش‌یافته", "High": "بالا", "Severe": "بحرانی"}
HORIZON_LABEL = {"week": "7-day", "month": "30-day"}

ODDS_NOTE = ("Source: Polymarket ceasefire contracts; probability = 1 - price of Yes. "
             "Market-implied estimate, not a forecast.")
ODDS_NOTE_FA = "منبع: قراردادهای آتش‌بس در پلی‌مارکت. برآورد بازار است، نه پیش‌بینی."


def e(v):
    return html.escape(str(v if v is not None else ""))


def header(title, now=None):
    s = stamp(now)
    return [
        f"<b>{e(title)}</b>",
        f"{s['greg']}  |  {s['jalali']}",
        s["time_line"],
    ]


def footer():
    return [f'{CHANNEL}  |  <a href="{DASHBOARD}">Dashboard</a>']


def odds_by_pair(odds):
    out = {}
    for r in (odds or {}).get("rows", []):
        out.setdefault(r["pair"], {"fa": r.get("pair_fa", r["pair"])})[r["horizon"]] = r
    return out


def short_date(deadline):
    # "Dec 22, 2026" -> "22 Dec"
    try:
        mon, day = deadline.split(",")[0].split()
        return f"{int(day)} {mon}"
    except Exception:
        return deadline


def odds_table(odds):
    """Monospace table, one row per pair."""
    pairs = odds_by_pair(odds)
    if not pairs:
        return None
    rows = [f"{'Pair':<13}{'7-day':>14}{'30-day':>15}"]
    for pair, d in pairs.items():
        cells = []
        for h in ("week", "month"):
            r = d.get(h)
            cells.append(f"{r['pct']}% ({short_date(r['deadline'])})" if r else "n/a")
        rows.append(f"{pair:<13}{cells[0]:>14}{cells[1]:>15}")
    return "<pre>" + e("\n".join(rows)) + "</pre>"


def odds_inline(odds):
    """One-line form for captions."""
    parts = []
    for pair, d in odds_by_pair(odds).items():
        vals = [f"{d[h]['pct']}% {HORIZON_LABEL[h]}" for h in ("week", "month") if h in d]
        if vals:
            parts.append(f"{pair} {', '.join(vals)}")
    return "; ".join(parts)


def odds_inline_fa(odds):
    parts = []
    for pair, d in odds_by_pair(odds).items():
        vals = []
        if "week" in d:
            vals.append(f"۷ روز {fa_num(d['week']['pct'])}٪")
        if "month" in d:
            vals.append(f"۳۰ روز {fa_num(d['month']['pct'])}٪")
        if vals:
            parts.append(f"{d['fa']}: {'، '.join(vals)}")
    return " | ".join(parts)


def indicators_fa(level, ind):
    r = ind.get("ratio")
    rel = fa_num(f"{r:.1f}") + " برابر میانگین ۶ روز قبل" if r else "میانگین پایه هنوز در حال شکل‌گیری است"
    return (f"فعالیت میدانی: {LEVEL_FA.get(level, level)}. "
            f"{fa_num(ind['kinetic24'])} گزارش درگیری در ۲۴ ساعت گذشته "
            f"({rel})، "
            f"{fa_num(ind['evac24'])} هشدار تخلیه، {fa_num(ind['notam24'])} اطلاعیه حریم هوایی.")
