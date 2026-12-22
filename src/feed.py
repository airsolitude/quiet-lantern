"""Shared settings for the location-report feed.

The feed address is not stored in this repository. It is read from two
repository secrets, FEED_API (base URL of the API) and FEED_ORIGIN (site origin
sent as Origin/Referer). Without them the run is marked as having no live data.

Only civilian-safety categories are republished. What a report's text may say
is decided in policy.py; shipping reports (vessels, tankers, ports) are kept.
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


def configured():
    return bool(API)


# Feed layers about shipping, when the feed has one, are shown as "Ships"
SHIP_LAYER = re.compile(r"ship|vessel|tanker|maritime|marine", re.I)
SHIP_LAYER_SKIP = re.compile(r"nav(y|al)|war", re.I)
SHIP_COLOR = "#00838f"

# A published report about a ship (not a port or a city named "Bandar"): kept on the map and in the
# feed, but left out of the kinetic count behind the ground activity level and signals.
# Persian: kashti, naftkesh, tanker, shenavar, lenj.
SHIP_REPORT = re.compile(
    r"\u06a9\u0634\u062a\u06cc|\u0646\u0641\u062a\u06a9\u0634|\u062a\u0627\u0646\u06a9\u0631|\u0634\u0646\u0627\u0648\u0631|\u0644\u0646\u062c|"
    r"\b(vessels?|ships?|shipping|tankers?|freighters?|container ship|bulk carrier|lng carrier|cargo ship|maritime|imo\s*\d{7})\b",
    re.I,
)


def is_ship_report(zone):
    """True for a published report about shipping: from a "Ships" layer, or whose text is about a vessel."""
    if zone.get("color") == SHIP_COLOR or zone.get("zone_name") == "Ships" or zone.get("ship"):
        return True
    text = zone.get("description_en") or zone.get("description_fa") or ""
    return bool(SHIP_REPORT.search(str(text)))


def is_ship_layer(layer):
    name = " ".join(str(layer.get(k) or "") for k in ("key", "nameEn"))
    return bool(SHIP_LAYER.search(name)) and not SHIP_LAYER_SKIP.search(name)
