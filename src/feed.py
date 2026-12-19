"""Shared settings for the location-report feed.

The feed address is not stored in this repository. It is read from two
repository secrets, FEED_API (base URL of the API) and FEED_ORIGIN (site origin
sent as Origin/Referer). Without them the run is marked as having no live data.

Only civilian-safety categories are republished, and any report whose text
goes beyond general civilian-safety information is dropped.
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


def is_sensitive(*texts):
    return any(t and SENSITIVE.search(str(t)) for t in texts)

# Headlines and statements touching these subjects are not republished either.
FORCES = re.compile(
    r"\u0633\u067e\u0627\u0647|\u0628\u0633\u06cc\u062c|\u067e\u0627\u0633\u062f\u0627\u0631|\u0627\u06cc\u0633\u062a|\u0628\u0627\u0632\u0631\u0633\u06cc|\u062a\u062c\u0645\u0639|\u0627\u0639\u062a\u0631\u0627\u0636|\u0645\u0639\u062a\u0631\u0636|\u062a\u0638\u0627\u0647\u0631\u0627\u062a|\u0628\u0627\u0632\u062f\u0627\u0634\u062a|\u062f\u0633\u062a\u06af\u06cc\u0631|\u0633\u0631\u06a9\u0648\u0628|\u0627\u0639\u062f\u0627\u0645|"
    r"\b(irgc|basij|sepah|pasdaran|revolutionary guards?|quds force|checkpoints?|gatherings?|protests?|"
    r"protesters?|demonstrat\w*|arrest\w*|detain\w*|crackdown|executions?|executed)\b",
    re.I,
)
