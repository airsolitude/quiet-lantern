"""Fetch recent civilian-safety reports from the location-report feed (see src/feed.py).

Writes data/active_zones.json (one entry per alert) and data/scrape_meta.json,
and reports live=true/false to the GitHub Actions step output.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import requests

from feed import API, HEADERS, LAYERS, SHIP_COLOR, configured, is_ship_layer
from policy import withheld_report

LOOKBACK_HOURS = int(os.getenv("MESH_LOOKBACK_HOURS", "24"))
MAX_ITEMS = int(os.getenv("MESH_MAX_ITEMS", "400"))

ALERT_LAYERS = LAYERS

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
JSON_PATH = os.path.join(DATA_DIR, "active_zones.json")
META_PATH = os.path.join(DATA_DIR, "scrape_meta.json")

session = requests.Session()
session.headers.update(HEADERS)


def _get(path, tries=3, timeout=30, **params):
    """GET with up to 3 tries (the feed slows down sharply on busy nights). Per-report details get one short try,
    so a slow feed cannot hold the run for long; a report whose details do not arrive is skipped."""
    for attempt in range(tries):
        try:
            r = session.get(f"{API}{path}", params=params or None, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except Exception:
            if attempt == tries - 1:
                raise


PUBLISHED = "https://airsolitude.github.io/quiet-lantern/data/active_zones.json"
TG_PATH = os.path.join(DATA_DIR, "tg_reports.json")


def fallback(since):
    """When the feed does not answer: the feed reports published with the page (still inside the window), and
    whether the Telegram news source answered in this run. The page then still refreshes with what is known."""
    zones = []
    try:
        r = requests.get(PUBLISHED, timeout=20, headers={"Cache-Control": "no-cache"})
        r.raise_for_status()
        for z in r.json():
            t = _parse_time(z.get("created_at"))
            if t and t >= since:
                zones.append(z)
    except Exception as e:
        print(f"published copy unavailable ({type(e).__name__})")
    try:
        with open(TG_PATH, encoding="utf-8") as f:
            tg_ok = bool(json.load(f).get("ok"))
    except Exception:
        tg_ok = False
    return zones, tg_ok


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
        elif is_ship_layer(layer):  # shipping reports, shown as "Ships"
            layers[layer["id"]] = dict(layer, nameEn="Ships", title="\u06a9\u0634\u062a\u06cc\u200c\u0647\u0627", ship=True)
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
        return _get(f"/features/{item['publicId']}", tries=1, timeout=20)
    except Exception:
        return None


def to_zone(detail, layer):
    if not detail or detail.get("status") not in (None, "active"):
        return None
    try:
        info0 = json.loads(detail.get("info") or "{}")
    except ValueError:
        info0 = {}
    if withheld_report(info0.get("description"), info0.get("description:en"), detail.get("title"), detail.get("name")):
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
        "city_fa": info.get("city") if info.get("city") != info.get("city:en") else None,
        "province_fa": info.get("province") if info.get("province") != info.get("province:en") else None,
        "description_en": info.get("description:en"),
        "description_fa": info.get("description"),
        "verified": detail.get("verificationTag"),
        "is_danger": bool(detail.get("isDanger")),
        "danger_radius_m": danger_m,
        "created_at": detail.get("createdAt"),
        "expires_at": detail.get("expirationDate"),
        "color": SHIP_COLOR if layer.get("ship") else ALERT_LAYERS.get(layer.get("key"), "red"),
        "radius_km": round(danger_m / 1000, 2) if danger_m else 5,
        "severity_index": 5 if detail.get("isDanger") else 3,
    }


def write_outputs(zones, live, note, feed_ok=True):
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
            "feed_ok": feed_ok,
            "scraped_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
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
    if not configured():
        write_outputs([], False, "feed not configured")
        return
    since = datetime.now(timezone.utc) - timedelta(hours=LOOKBACK_HOURS)
    try:
        layers = load_layers()
        feed = load_recent_feed(set(layers), since)
        print(f"{len(feed)} alert items in the last {LOOKBACK_HOURS}h; fetching details...")
        with ThreadPoolExecutor(max_workers=8) as pool:
            details = list(pool.map(load_detail, feed))
        zones = [z for z in (to_zone(d, layers.get(it["layerId"], {})) for it, d in zip(feed, details)) if z]
    except Exception as e:
        zones, tg_ok = fallback(since)
        # live stays true when another live source (the Telegram news source) answered, so the page still updates
        write_outputs(zones, tg_ok, f"feed API error ({type(e).__name__}); kept {len(zones)} published feed reports", feed_ok=False)
        return

    # A reachable API with zero alerts is still a real, live result
    write_outputs(zones, True, f"{len(zones)} alerts in the last {LOOKBACK_HOURS}h")


if __name__ == "__main__":
    sys.exit(main())
