"""Shared formatting: Gregorian / Solar Hijri dates, Tehran time, Persian digits.

No external calendar dependency: Solar Hijri conversion uses the standard
arithmetic algorithm (valid for 1979-2100, which covers this project).
"""
from datetime import datetime, timezone

import pytz

TEHRAN = pytz.timezone("Asia/Tehran")
CHANNEL = "@urbantransitmesh"
DASHBOARD = "https://airsolitude.github.io/quiet-lantern/"

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
FA_MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
             "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
FA_WEEKDAYS = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]  # Monday first


def fa_num(v):
    return str(v).translate(FA_DIGITS)


def to_jalali(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = (355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400
            + gd + g_d_m[gm - 1])
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm, jd = 1 + days // 31, 1 + days % 31
    else:
        jm, jd = 7 + (days - 186) // 30, 1 + (days - 186) % 30
    return jy, jm, jd


def parse_ts(v):
    try:
        t = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def stamp(now=None):
    """Dict of date/time strings for a moment, in both calendars."""
    now = now or datetime.now(timezone.utc)
    t = now.astimezone(TEHRAN)
    u = now.astimezone(timezone.utc)
    jy, jm, jd = to_jalali(t.year, t.month, t.day)
    return {
        "greg": t.strftime("%a %d %b %Y"),                       # Tue 15 Dec 2026
        "jalali": f"{FA_WEEKDAYS[t.weekday()]} {fa_num(jd)} {FA_MONTHS[jm - 1]} {fa_num(jy)}",
        "jalali_num": f"{jy}/{jm:02d}/{jd:02d}",
        "irst": t.strftime("%H:%M"),
        "utc": u.strftime("%H:%M"),
        "time_line": f"{t:%H:%M} IRST (UTC+03:30) / {u:%H:%M} UTC",
        "time_line_fa": f"ساعت {fa_num(t.strftime('%H:%M'))} به وقت تهران",
    }
