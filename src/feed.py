"""Shared settings for the location-report feed.

The feed address is not stored in this repository. It is read from two
repository secrets, FEED_API (base URL of the API) and FEED_ORIGIN (site origin
sent as Origin/Referer). Without them the run is marked as having no live data.

Only civilian-safety categories are republished, and any report whose text
mentions military, security-force or checkpoint details is dropped.
"""
import os
import re

API = os.getenv("FEED_API", "").strip().rstrip("/")
ORIGIN = os.getenv("FEED_ORIGIN", "").strip().rstrip("/")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json",
}
if ORIGIN:
    HEADERS.update({"Origin": ORIGIN, "Referer": ORIGIN + "/"})

# Categories republished (category key -> map colour). Everything else is ignored.
LAYERS = {
    "evacArea": "#d50000",       # Evacuation warning
    "targets": "#b71c1c",        # Confirmed attack
    "newTargets": "#b71c1c",     # Confirmed attack
    "strikePoint": "#e65100",    # Strike
    "FieldReport": "#ff9100",    # Field report
    "citizenReport": "#ffab00",  # Citizen report
    "notam": "#455a64",          # Airspace notice
    "earthquake": "#5d4037",     # Earthquake
}
KINETIC = {"targets", "newTargets", "strikePoint", "FieldReport"}

# Reports whose text touches these subjects are never published.
SENSITIVE = re.compile(
    r"سپاه|بسیج|پاسدار|پادگان|نظامی|ارتش|انتظامی|امنیتی|یگان|ایست|بازرسی|تجمع|نیروهای|نیروی|پایگاه|قرارگاه|"
    r"اعتراض|معترض|تظاهرات|راهپیمایی|بازداشت|دستگیر|موشکی|لانچر|پرتاب|شلیک|پدافند|رهگیر|جنگنده|شکاری|رادار|ناوچه|ناوگان|ناو |شناور نظامی|سایت|"
    r"\b(irgc|basij|sepah|pasdaran|military|army|armed forces|security forces|police|checkpoints?|"
    r"gatherings?|rally|rallies|protests?|demonstrat\w*|arrests?|bases?|barracks|garrison|"
    r"launch\w*|fired from|fighter jets?|fighters|intercept\w*|air defen[cs]e|radar|navy|naval|warships?|troops?|convoy|militia)\b",
    re.I,
)


def configured():
    return bool(API)


def is_sensitive(*texts):
    return any(t and SENSITIVE.search(str(t)) for t in texts)
