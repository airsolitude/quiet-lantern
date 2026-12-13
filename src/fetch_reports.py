import asyncio
import json
import os
from datetime import datetime, timezone

from playwright.async_api import async_playwright

TARGET_URL = ""
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
JSON_PATH = os.path.join(DATA_DIR, "active_zones.json")
META_PATH = os.path.join(DATA_DIR, "scrape_meta.json")

# Rough bounding box for Iran, used to drop junk coordinates
LAT_RANGE = (24.0, 40.5)
LON_RANGE = (43.5, 63.5)

intercepted_zones = []
seen = set()


def _first(item, *keys):
    for k in keys:
        v = item.get(k)
        if v not in (None, ""):
            return v
    return None


def _add_zone(name, lat, lon):
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return
    if not (LAT_RANGE[0] <= lat <= LAT_RANGE[1] and LON_RANGE[0] <= lon <= LON_RANGE[1]):
        return
    key = (round(lat, 5), round(lon, 5), str(name))
    if key in seen:
        return
    seen.add(key)
    intercepted_zones.append({
        "zone_name": str(name or "Live Alert"),
        "lat": lat,
        "lon": lon,
        "radius_km": 5,
        "color": "red",
        "severity_index": 5,
    })


def _walk(data, depth=0):
    """Find marker-like objects in any JSON shape: plain lists, nested dicts, GeoJSON."""
    if depth > 6:
        return
    if isinstance(data, list):
        for x in data:
            _walk(x, depth + 1)
        return
    if not isinstance(data, dict):
        return

    # GeoJSON Feature with a Point geometry
    geom = data.get("geometry")
    if isinstance(geom, dict) and geom.get("type") == "Point":
        coords = geom.get("coordinates") or []
        if len(coords) >= 2:
            props = data.get("properties") or {}
            name = _first(props, "name", "title", "type", "category")
            _add_zone(name, coords[1], coords[0])
        return

    lat = _first(data, "lat", "latitude")
    lon = _first(data, "lng", "lon", "long", "longitude")
    if lat is not None and lon is not None:
        _add_zone(_first(data, "name", "title", "type", "category"), lat, lon)
        return

    for v in data.values():
        if isinstance(v, (list, dict)):
            _walk(v, depth + 1)


async def intercept_response(response):
    if response.status != 200:
        return
    if "json" not in response.headers.get("content-type", ""):
        return
    try:
        data = await response.json()
    except Exception:
        return
    before = len(intercepted_zones)
    _walk(data)
    added = len(intercepted_zones) - before
    if added:
        print(f" intercepted {added} markers from: {response.url}")


def _write_outputs(zones, live, note):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(zones, f, indent=4, ensure_ascii=False)
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "live": live,
            "count": len(zones),
            "note": note,
            "scraped_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": TARGET_URL,
        }, f, indent=2, ensure_ascii=False)

    # Tell the workflow whether this run has real data worth broadcasting
    gh_out = os.getenv("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a") as f:
            f.write(f"live={'true' if live else 'false'}\n")
            f.write(f"count={len(zones)}\n")
    print(f"Saved {len(zones)} zones to {JSON_PATH} (live={live}): {note}")


async def fetch_reports_data():
    print(f"Starting network interceptor for {TARGET_URL} ...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                viewport={"width": 1920, "height": 1080},
                locale="fa-IR",
            )
            page = await context.new_page()
            page.on("response", intercept_response)

            # networkidle can hang forever on sites with analytics/websockets;
            # load the DOM, then give the map time to fetch its data.
            await page.goto(TARGET_URL, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(15000)
        except Exception as e:
            print(f"Scraping failed: {e}")
        finally:
            await browser.close()

    if intercepted_zones:
        _write_outputs(intercepted_zones, True, "intercepted live marker data")
    else:
        # Never invent markers: publish an empty, clearly-flagged dataset instead.
        _write_outputs([], False, "no live marker data intercepted")


if __name__ == "__main__":
    asyncio.run(fetch_reports_data())
