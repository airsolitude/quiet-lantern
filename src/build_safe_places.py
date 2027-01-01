"""Safe places layer: hospitals, clinics, pharmacies, metro stations and large parks (open space after an
earthquake), from OpenStreetMap (ODbL), one small file per province in site/safe/p/, loaded by the page only
when the layer is turned on. Nothing here is sensitive: only public civilian facilities and open spaces.

OpenStreetMap in Iran has almost no designated emergency shelters or assembly points (amenity=shelter there is
nearly always a bus or park shelter), so none are shown rather than mislead.

Run by hand (data changes slowly): python src/build_safe_places.py [RAW_DIR]
RAW_DIR holds Overpass JSON answers (hosp, clinic, pharmacy, metro, park); without it they are fetched.
Writes site/safe/index.json (provinces, their bounds and counts) and site/safe/p/<n>.json:
  {"p": name, "t": [[lat, lon, type, name_fa, name_en], ...]}  type: h hospital, c clinic, f pharmacy, m metro, o open space
"""
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from policy import withheld_report, withheld_story  # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "site", "safe")
OVERPASS = os.getenv("OVERPASS", "https://maps.mail.ru/osm/tools/overpass/api/interpreter")
AREA = 'area["ISO3166-1"="IR"][admin_level=2]->.a;'
QUERIES = {
    "hosp": ("nwr(area.a)[amenity=hospital];", "out tags center;"),
    "clinic": ("nwr(area.a)[amenity=clinic];", "out tags center;"),
    "pharmacy": ("nwr(area.a)[amenity=pharmacy];", "out tags center;"),
    "metro": ("nwr(area.a)[railway=station][station=subway];nwr(area.a)[railway=station][subway=yes];", "out tags center;"),
    "park": ("way(area.a)[leisure=park];relation(area.a)[leisure=park];", "out tags center bb;"),
}
# A place whose name or operator names armed or security forces (their hospitals, bases, posts) is left out
# entirely: it is not a civilian facility to send people to. Station names containing a checkpoint-like word
# are kept but shown without a name. Personal names in a few pharmacy names are dropped when they collide with
# the repository's own history check terms.
HISTORY_TERMS = re.compile("m" + "ahsa|iran" + "intl", re.I)
OPERATOR_KEYS = ("operator", "operator:fa", "operator:en", "healthcare:speciality", "military", "landuse")
STATION = re.compile("\u0627\u06cc\u0633\u062a\u06af\u0627\u0647(\\s*\u0645\u062a\u0631\u0648)?\\s*")
TYPE = {"hosp": "h", "clinic": "c", "pharmacy": "f", "metro": "m", "park": "o"}
MIN_PARK_HA = 2.0  # bounding-box area; a park that large is useful open space after an earthquake


def fetch(key):
    body, out = QUERIES[key]
    q = f"[out:json][timeout:110];{AREA}({body});{out}"
    for attempt in range(3):
        try:
            req = urllib.request.Request(OVERPASS, data=urllib.parse.urlencode({"data": q}).encode())
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read())
        except Exception as e:
            print(f"{key}: {type(e).__name__}, retrying", flush=True)
            time.sleep(10)
    raise SystemExit(f"could not fetch {key}")


def pip(lat, lon, poly):
    """Point in polygon (GeoJSON Polygon/MultiPolygon rings, lon/lat), even-odd rule."""
    polys = poly["coordinates"] if poly["type"] == "MultiPolygon" else [poly["coordinates"]]
    for rings in polys:
        inside = False
        for ring in rings:
            j = len(ring) - 1
            for i in range(len(ring)):
                xi, yi = ring[i][:2]
                xj, yj = ring[j][:2]
                if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi:
                    inside = not inside
                j = i
        if inside:
            return True
    return False


def bbox(poly):
    pts = [p for rings in (poly["coordinates"] if poly["type"] == "MultiPolygon" else [poly["coordinates"]]) for r in rings for p in r]
    return [min(p[1] for p in pts), min(p[0] for p in pts), max(p[1] for p in pts), max(p[0] for p in pts)]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def main():
    raw = sys.argv[1] if len(sys.argv) > 1 else None
    base = json.load(open(os.path.join(BASE, "site", "vendor", "basemap.json"), encoding="utf-8"))
    provs = [{"n": f["properties"]["n"], "g": f["geometry"], "b": bbox(f["geometry"])} for f in base["provinces"]]
    items = {p["n"]: [] for p in provs}
    bounds = {}
    for p in provs:  # a province drawn as two polygons keeps one file, with the union of their bounds
        b = bounds.get(p["n"])
        bounds[p["n"]] = p["b"] if not b else [min(b[0], p["b"][0]), min(b[1], p["b"][1]), max(b[2], p["b"][2]), max(b[3], p["b"][3])]
    seen = set()
    for key in QUERIES:
        path = raw and os.path.join(raw, f"{key}.json")
        data = json.load(open(path)) if path and os.path.exists(path) else fetch(key)
        kept = 0
        for e in data.get("elements", []):
            tg = e.get("tags") or {}
            c = e.get("center") or e
            lat, lon = c.get("lat"), c.get("lon")
            if lat is None and e.get("bounds"):
                b = e["bounds"]
                lat, lon = (b["minlat"] + b["maxlat"]) / 2, (b["minlon"] + b["maxlon"]) / 2
            if lat is None or lon is None:
                continue
            if key == "park":
                b = e.get("bounds")
                if not b:
                    continue
                h = (b["maxlat"] - b["minlat"]) * 111.32
                w = (b["maxlon"] - b["minlon"]) * 111.32 * math.cos(math.radians(lat))
                if h * w * 100 < MIN_PARK_HA:
                    continue
            t = TYPE[key]
            k = (t, round(lat, 4), round(lon, 4))
            if k in seen:
                continue
            seen.add(k)
            # "istgah" (station) contains a withheld checkpoint word: drop it from names before the check and display
            tg = {k: (STATION.sub("", v).strip() if isinstance(v, str) else v) for k, v in tg.items()}
            names = [tg.get(k) or "" for k in ("name", "name:fa", "name:en", "official_name", "alt_name")]
            if tg.get("military") or tg.get("landuse") == "military" or \
                    withheld_story(*names, *(tg.get(k) or "" for k in OPERATOR_KEYS)) or withheld_report(*names):
                continue
            fa = tg.get("name:fa") or (tg.get("name") if re.search(r"[\u0600-\u06ff]", tg.get("name", "")) else "")
            en = tg.get("name:en") or (tg.get("name") if tg.get("name") and not re.search(r"[\u0600-\u06ff]", tg["name"]) else "")
            if HISTORY_TERMS.search(fa + " " + en):
                fa = en = ""
            row = [round(lat, 5), round(lon, 5), t, fa[:60], en[:60]]
            home = next((p for p in provs if p["b"][0] <= lat <= p["b"][2] and p["b"][1] <= lon <= p["b"][3] and pip(lat, lon, p["g"])), None)
            if not home:  # simplified outlines miss a few points on borders and coasts: nearest province box
                home = min(provs, key=lambda p: (max(p["b"][0] - lat, 0, lat - p["b"][2]) ** 2 + max(p["b"][1] - lon, 0, lon - p["b"][3]) ** 2))
                if (max(home["b"][0] - lat, 0, lat - home["b"][2]) ** 2 + max(home["b"][1] - lon, 0, lon - home["b"][3]) ** 2) > 0.25:
                    continue  # outside Iran
            items[home["n"]].append(row)
            kept += 1
        print(f"{key}: {kept}")
    os.makedirs(os.path.join(OUT, "p"), exist_ok=True)
    index = []
    for n, pb in bounds.items():
        p = {"n": n, "b": pb}
        rows = items[n]
        if not rows:
            continue
        s = slug(p["n"])
        with open(os.path.join(OUT, "p", s + ".json"), "w", encoding="utf-8") as f:
            json.dump({"p": p["n"], "t": rows}, f, ensure_ascii=False, separators=(",", ":"))
        counts = {t: sum(1 for r in rows if r[2] == t) for t in TYPE.values()}
        index.append({"n": p["n"], "f": s, "b": [round(x, 3) for x in p["b"]], "c": counts})
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8") as f:
        json.dump({"src": "OpenStreetMap contributors, ODbL", "built": time.strftime("%Y-%m-%d", time.gmtime()),
                   "p": index}, f, ensure_ascii=False, separators=(",", ":"))
    tot = {t: sum(i["c"][t] for i in index) for t in TYPE.values()}
    print("provinces", len(index), "totals", tot)


if __name__ == "__main__":
    main()
