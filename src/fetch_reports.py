"""Fetch recent civilian-safety alerts from the feed's public API.

Writes data/active_zones.json (one entry per alert) and data/scrape_meta.json,
and reports live=true/false to the GitHub Actions step output.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import requests

API = ""
SOURCE_SITE = ""
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Origin": "",
    "Referer": "",
    "Accept": "application/json",
}

LOOKBACK_HOURS = int(os.getenv("MESH_LOOKBACK_HOURS", "24"))
MAX_ITEMS = int(os.getenv("MESH_MAX_ITEMS", "400"))

# Alert layers we republish (layer key -> map colour). Static reference layers
# (bases, hospitals, etc.) and the live air/marine traffic feeds are left out.
ALERT_LAYERS = {
    "evacArea": "#d50000",         # Evacuation Warning
    "targets": "#b71c1c",          # Confirmed Attacks
    "newTargets": "#b71c1c",       # Confirmed Attacks
    "strikePoint": "#e65100",      # Strikes
    "FieldReport": "#ff9100",      # Field Report
    "citizenReport": "#ffab00",    # Citizen Report
    "Checkpoint": "#6a1b9a",       # Checkpoint
    "regimeGathering": "#4a148c",  # Regime Forces Gathering
    "protestPoint": "#1565c0",     # Protests
    "MaritimeEvents": "#00838f",   # Maritime Events
    "notam": "#455a64",            # Airspace notices
    "earthquake": "#5d4037",       # Earthquakes
}

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
JSON_PATH = os.path.join(DATA_DIR, "active_zones.json")
META_PATH = os.path.join(DATA_DIR, "scrape_meta.json")

session = requests.Session()
session.headers.update(HEADERS)


def _get(path, **params):
    r = session.get(f"{API}{path}", params=params or None, timeout=20)
    r.raise_for_status()
    return r.json()


def _parse_time(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _point(coords):
    """Return (lat, lon) from the shapes the API uses."""
    if isinstance(coords, str):
        try:
            coords = json.loads(coords)
        except ValueError:
            return None
    if isinstance(coords, dict):
        lat, lon = coords.get("lat"), coords.get("lng", coords.get("lon"))
        if lat is not None and lon is not None:
            return float(lat), float(lon)
        if coords.get("type") == "Point":
            coords = coords.get("coordinates")
    if isinstance(coords, (list, tuple)) and len(coords) >= 2 and all(isinstance(c, (int, float)) for c in coords[:2]):
        return float(coords[1]), float(coords[0])  # GeoJSON order is [lon, lat]
    return None


def load_layers():
    layers = {}
    for layer in _get("/layers").get("data", []):
        if layer.get("key") in ALERT_LAYERS:
            layers[layer["id"]] = layer
    return layers


def load_recent_feed(layer_ids, since):
    items, cursor = [], None
    while len(items) < MAX_ITEMS:
        params = {"limit": 50}
        if cursor:
            params["before"] = cursor
        page = _get("/features/feed", **params)
        batch = page.get("data", [])
        if not batch:
            break
        stop = False
        for it in batch:
            created = _parse_time(it.get("createdAt"))
            if created and created < since:
                stop = True
                break
            if it.get("layerId") in layer_ids:
                items.append(it)
        if stop or not page.get("hasMore") or not page.get("nextCursor"):
            break
        cursor = page["nextCursor"]
    return items[:MAX_ITEMS]


def load_detail(item):
    try:
        return _get(f"/features/{item['publicId']}")
    except Exception:
        return None


def to_zone(detail, layer):
    if not detail or detail.get("status") not in (None, "active"):
        return None
    pt = _point(detail.get("coordinates"))
    if not pt:
        return None
    try:
        info = json.loads(detail.get("info") or "{}")
    except ValueError:
        info = {}
    danger_m = detail.get("dangerRadiusMeters") if detail.get("isDanger") else None
    return {
        "zone_name": layer.get("nameEn") or layer.get("key"),
        "zone_name_fa": layer.get("title"),
        "layer": layer.get("key"),
        "lat": pt[0],
        "lon": pt[1],
        "city": info.get("city:en") or info.get("city"),
        "province": info.get("province:en") or info.get("province"),
        "description_en": info.get("description:en"),
        "description_fa": info.get("description"),
        "verified": detail.get("verificationTag"),
        "is_danger": bool(detail.get("isDanger")),
        "danger_radius_m": danger_m,
        "created_at": detail.get("createdAt"),
        "expires_at": detail.get("expirationDate"),
        "color": ALERT_LAYERS.get(layer.get("key"), "red"),
        "radius_km": round(danger_m / 1000, 2) if danger_m else 5,
        "severity_index": 5 if detail.get("isDanger") else 3,
        "source_id": detail.get("publicId"),
    }


def write_outputs(zones, live, note):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(zones, f, indent=2, ensure_ascii=False)
    by_layer = {}
    for z in zones:
        by_layer[z["zone_name"]] = by_layer.get(z["zone_name"], 0) + 1
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "live": live,
            "count": len(zones),
            "by_layer": by_layer,
            "lookback_hours": LOOKBACK_HOURS,
            "note": note,
            "scraped_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": SOURCE_SITE,
        }, f, indent=2, ensure_ascii=False)
    gh_out = os.getenv("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a") as f:
            f.write(f"live={'true' if live else 'false'}\n")
            f.write(f"count={len(zones)}\n")
    print(f"Saved {len(zones)} alerts (live={live}): {note}")
    for name, n in sorted(by_layer.items(), key=lambda kv: -kv[1]):
        print(f"  {name}: {n}")


def main():
    since = datetime.now(timezone.utc) - timedelta(hours=LOOKBACK_HOURS)
    try:
        layers = load_layers()
        feed = load_recent_feed(set(layers), since)
        print(f"{len(feed)} alert items in the last {LOOKBACK_HOURS}h; fetching details...")
        with ThreadPoolExecutor(max_workers=8) as pool:
            details = list(pool.map(load_detail, feed))
        zones = [z for z in (to_zone(d, layers.get(it["layerId"], {})) for it, d in zip(feed, details)) if z]
    except Exception as e:
        write_outputs([], False, f"API error: {type(e).__name__}")
        return

    # A reachable API with zero alerts is still a real, live result
    write_outputs(zones, True, f"{len(zones)} alerts in the last {LOOKBACK_HOURS}h")


if __name__ == "__main__":
    sys.exit(main())
