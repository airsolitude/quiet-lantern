"""Shared settings for the location-report feed.

The feed address is not stored in this repository. It is read from two
repository secrets, FEED_API (base URL of the API) and FEED_ORIGIN (site origin
sent as Origin/Referer). Without them the run is marked as having no live data.

Only civilian-safety categories are republished, and any report whose text
goes beyond general civilian-safety information is dropped. Shipping reports
(vessels, tankers, ports) are kept.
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

# Reports whose text touches these subjects are never published (non-ASCII written as escapes).
SENSITIVE = re.compile(
    r"\u0633\u067e\u0627\u0647|\u0628\u0633\u06cc\u062c|\u067e\u0627\u0633\u062f\u0627\u0631|\u067e\u0627\u062f\u06af\u0627\u0646|\u0646\u0638\u0627\u0645\u06cc|\u0627\u0631\u062a\u0634|\u0627\u0646\u062a\u0638\u0627\u0645\u06cc|\u0627\u0645\u0646\u06cc\u062a\u06cc|\u06cc\u06af\u0627\u0646|\u0627\u06cc\u0633\u062a|\u0628\u0627\u0632\u0631\u0633\u06cc|\u062a\u062c\u0645\u0639|\u0646\u06cc\u0631\u0648\u0647\u0627\u06cc|\u0646\u06cc\u0631\u0648\u06cc|\u067e\u0627\u06cc\u06af\u0627\u0647|\u0642\u0631\u0627\u0631\u06af\u0627\u0647|"
    r"\u0627\u0639\u062a\u0631\u0627\u0636|\u0645\u0639\u062a\u0631\u0636|\u062a\u0638\u0627\u0647\u0631\u0627\u062a|\u0631\u0627\u0647\u067e\u06cc\u0645\u0627\u06cc\u06cc|\u0628\u0627\u0632\u062f\u0627\u0634\u062a|\u062f\u0633\u062a\u06af\u06cc\u0631|\u0645\u0648\u0634\u06a9\u06cc|\u0644\u0627\u0646\u0686\u0631|\u067e\u0631\u062a\u0627\u0628|\u0634\u0644\u06cc\u06a9|\u067e\u062f\u0627\u0641\u0646\u062f|\u0631\u0647\u06af\u06cc\u0631|\u062c\u0646\u06af\u0646\u062f\u0647|\u0634\u06a9\u0627\u0631\u06cc|\u0631\u0627\u062f\u0627\u0631|\u0646\u0627\u0648\u0686\u0647|\u0646\u0627\u0648\u06af\u0627\u0646|\u0646\u0627\u0648 |\u0634\u0646\u0627\u0648\u0631 \u0646\u0638\u0627\u0645\u06cc|\u0633\u0627\u06cc\u062a|"
    r"\b(irgc|basij|sepah|pasdaran|military|army|armed forces|security forces|police|checkpoints?|"
    r"gatherings?|rally|rallies|protests?|demonstrat\w*|arrests?|bases?|barracks|garrison|"
    r"launch\w*|fired from|fighter jets?|fighters|intercept\w*|air defen[cs]e|radar|navy|naval|warships?|troops?|convoy|militia)\b",
    re.I,
)


def configured():
    return bool(API)


# Shipping reports (vessels, tankers, ports) are kept. Their wording sometimes trips the filter on a
# harmless phrase ("went off radar", "ship-tracking site"), so only in a text that is about shipping
# are these exact phrases set aside before the check. Every other term above still applies to it.
SHIP = re.compile(
    r"\u06a9\u0634\u062a\u06cc|\u0646\u0641\u062a\u06a9\u0634|\u062a\u0627\u0646\u06a9\u0631|\u0634\u0646\u0627\u0648\u0631|\u0628\u0627\u0631\u0628\u0631\u06cc|\u0644\u0646\u06af\u0631|\u0627\u0633\u06a9\u0644\u0647|\u0628\u0646\u062f\u0631|"
    r"\b(vessels?|ships?|shipping|tankers?|cargo|freighters?|container ship|bulk carrier|lng carrier|anchor(ed|age)?|moored|docked|berth(ed)?|ports?|harbou?r|imo)\b",
    re.I,
)
SHIP_BENIGN = re.compile(
    r"(\u0648\u0628[\s\u200c]*)?\u0633\u0627\u06cc\u062a(\s*|\u200c)(\u0647\u0627\u06cc)?\s*(\u0631\u062f\u06cc\u0627\u0628\u06cc|\u0631\u0635\u062f)|"
    r"\u0627\u0632\s+(\u0635\u0641\u062d\u0647\s+)?\u0631\u0627\u062f\u0627\u0631\s+(\u062e\u0627\u0631\u062c|\u0645\u062d\u0648|\u0646\u0627\u067e\u062f\u06cc\u062f)|"
    r"\b((went|goes|go|going|gone|dropped|disappeared|vanished)\s+(off|from)\s+(the\s+)?radars?|off[- ]radar|"
    r"(vessel|ship|marine)[- ]tracking\s+(web)?sites?)\b",
    re.I,
)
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


def is_sensitive(*texts):
    for t in texts:
        if not t:
            continue
        t = str(t)
        if SHIP.search(t):
            t = SHIP_BENIGN.sub(" ", t)
        if SENSITIVE.search(t):
            return True
    return False

# Headlines, statements and digest points naming armed forces are not republished either.
# Persian: artesh, nezami (also catches compounds with it), niroohaye mosallah, sarbaz.
ARMY = re.compile(
    r"\u0627\u0631\u062a\u0634|\u0646\u0638\u0627\u0645\u06cc|\u0646\u06cc\u0631\u0648\u0647\u0627\u06cc[\s\u200c]*\u0645\u0633\u0644\u062d|\u0633\u0631\u0628\u0627\u0632|"
    r"militar\w*|\b(army|armies|armed forces|soldiers?|troops?)\b",
    re.I,
)

# Headlines and statements touching these subjects are not republished either.
_FORCES = re.compile(
    r"\u0633\u067e\u0627\u0647|\u0628\u0633\u06cc\u062c|\u067e\u0627\u0633\u062f\u0627\u0631|\u0627\u06cc\u0633\u062a|\u0628\u0627\u0632\u0631\u0633\u06cc|\u062a\u062c\u0645\u0639|\u0627\u0639\u062a\u0631\u0627\u0636|\u0645\u0639\u062a\u0631\u0636|\u062a\u0638\u0627\u0647\u0631\u0627\u062a|\u0628\u0627\u0632\u062f\u0627\u0634\u062a|\u062f\u0633\u062a\u06af\u06cc\u0631|\u0633\u0631\u06a9\u0648\u0628|\u0627\u0639\u062f\u0627\u0645|"
    r"\b(irgc|basij|sepah|pasdaran|revolutionary guards?|quds force|checkpoints?|gatherings?|protests?|"
    r"protesters?|demonstrat\w*|arrest\w*|detain\w*|crackdown|executions?|executed)\b",
    re.I,
)


FORCES = re.compile(_FORCES.pattern + "|" + ARMY.pattern, re.I)
