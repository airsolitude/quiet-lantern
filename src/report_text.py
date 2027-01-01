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


def pct_en(n):
    """A whole-number percent for display, never reading as certain: 1-99, else "over 99%" / "under 1%"."""
    n = round(float(n))
    return "over 99%" if n >= 100 else "under 1%" if n <= 0 else f"{n}%"


def pct_fa(n):
    n = round(float(n))
    return "بیش از ۹۹٪" if n >= 100 else "کمتر از ۱٪" if n <= 0 else f"{fa_num(n)}٪"


def e(v):
    return html.escape(str(v if v is not None else ""))


def header(title, now=None):
    s = stamp(now)
    return [
        f"<b>{e(title)}</b>",
        f"{s['greg']}  |  {s['jalali']}",
        s["time_line"],
    ]


INDEPENDENT = ("Quiet Lantern is independent and not affiliated with any country, government, party or group. "
               "It is not a spy tool, collects no personal information, and exists only for people's safety.")
INDEPENDENT_FA = ("\u0633\u0648\u0633\u0648 \u0645\u0633\u062a\u0642\u0644 \u0627\u0633\u062a \u0648 \u0628\u0647 \u0647\u06cc\u0686 \u06a9\u0634\u0648\u0631\u060c \u062f\u0648\u0644\u062a\u060c \u062d\u0632\u0628 \u06cc\u0627 \u06af\u0631\u0648\u0647\u06cc \u0648\u0627\u0628\u0633\u062a\u0647 \u0646\u06cc\u0633\u062a. "
                  "\u0627\u0628\u0632\u0627\u0631 \u062c\u0627\u0633\u0648\u0633\u06cc \u0646\u06cc\u0633\u062a\u060c \u0647\u06cc\u0686 \u0627\u0637\u0644\u0627\u0639\u0627\u062a \u0634\u062e\u0635\u06cc \u062c\u0645\u0639 \u0646\u0645\u06cc\u200c\u06a9\u0646\u062f \u0648 \u0641\u0642\u0637 \u0628\u0631\u0627\u06cc \u0627\u06cc\u0645\u0646\u06cc \u0645\u0631\u062f\u0645 \u0633\u0627\u062e\u062a\u0647 \u0634\u062f\u0647 \u0627\u0633\u062a.")


def footer():
    """Last lines of every Telegram post: the independence statement (Persian, then English), channel and dashboard."""
    return [f"<i>{INDEPENDENT_FA}</i>", f"<i>{INDEPENDENT}</i>", f'{CHANNEL}  |  <a href="{DASHBOARD}">Dashboard</a>']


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
    rows = [f"{'Pair':<13}{'7-day':>22}{'30-day':>23}"]
    for pair, d in pairs.items():
        cells = []
        for h in ("week", "month"):
            r = d.get(h)
            cells.append(f"{pct_en(r['pct'])} ({short_date(r['deadline'])})" if r else "n/a")
        rows.append(f"{pair:<13}{cells[0]:>22}{cells[1]:>23}")
    return "<pre>" + e("\n".join(rows)) + "</pre>"


def odds_inline(odds):
    """One-line form for captions."""
    parts = []
    for pair, d in odds_by_pair(odds).items():
        vals = [f"{pct_en(d[h]['pct'])} {HORIZON_LABEL[h]}" for h in ("week", "month") if h in d]
        if vals:
            parts.append(f"{pair} {', '.join(vals)}")
    return "; ".join(parts)


def odds_inline_fa(odds):
    parts = []
    for pair, d in odds_by_pair(odds).items():
        vals = []
        if "week" in d:
            vals.append(f"۷ روز {pct_fa(d['week']['pct'])}")
        if "month" in d:
            vals.append(f"۳۰ روز {pct_fa(d['month']['pct'])}")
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
