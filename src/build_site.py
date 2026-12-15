"""Build the GitHub Pages dashboard in ./public.

public/index.html  - dashboard (English / Persian, light / dark), rendered client-side from site/template.html
public/vendor/     - self-hosted Leaflet for the interactive map
public/map.html    - the self-contained offline map (mesh_map_offline.html), download only
public/data/*.json - the raw data behind the page
"""
import json
import os
import shutil
from datetime import datetime, timezone

from fmt import CHANNEL, parse_ts

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
PUB = os.path.join(BASE, "public")
SITE = os.path.join(BASE, "site")
TELEGRAM = "https://t.me/" + CHANNEL.lstrip("@")


def load(name, default):
    try:
        with open(os.path.join(DATA, name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def iso(ts):
    t = parse_ts(ts)
    return t.isoformat() if t else ""


def deadline_iso(s):
    try:
        return datetime.strptime(s, "%b %d, %Y").replace(hour=12, tzinfo=timezone.utc).isoformat()
    except Exception:
        return ""


def first_line(s):
    return (s or "").split("\n")[0].strip()


def make_alerts(zones):
    def num(v):
        try:
            return round(float(v), 5)
        except (TypeError, ValueError):
            return None

    return [{
        "k": i, "lat": num(z.get("lat")), "lon": num(z.get("lon")),
        "r": int(z["danger_radius_m"]) if z.get("danger_radius_m") else 0, "danger": bool(z.get("is_danger")),
        "type": z.get("zone_name") or "", "type_fa": z.get("zone_name_fa") or "",
        "color": z.get("color") or "#8a8f98",
        "place": ", ".join(x for x in (z.get("city"), z.get("province")) if x),
        "en": first_line(z.get("description_en")), "fa": first_line(z.get("description_fa")),
        "t": iso(z.get("created_at")), "verified": z.get("verified") == "verified",
    } for i, z in enumerate(sorted(zones, key=lambda z: iso(z.get("created_at")), reverse=True)[:500])]


def main():
    os.makedirs(os.path.join(PUB, "data"), exist_ok=True)
    zones = load("active_zones.json", [])
    meta = load("scrape_meta.json", {})
    brief = load("brief.json", {})

    for name in ("active_zones.json", "scrape_meta.json", "brief.json", "odds_history.json"):
        src = os.path.join(DATA, name)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(PUB, "data", name))
    map_src = os.path.join(BASE, "mesh_map_offline.html")
    has_map = os.path.exists(map_src)
    if has_map:
        shutil.copy(map_src, os.path.join(PUB, "map.html"))
    if os.path.exists(os.path.join(BASE, "alert_map.png")):
        shutil.copy(os.path.join(BASE, "alert_map.png"), os.path.join(PUB, "alert_map.png"))

    fa_names = {z.get("zone_name"): z.get("zone_name_fa") for z in zones if z.get("zone_name_fa")}
    def num(v):
        try:
            return round(float(v), 5)
        except (TypeError, ValueError):
            return None

    alerts = make_alerts(zones)

    news = brief.get("news", [])
    picks = [n for n in news if n.get("escalation")][:8] + [n for n in news if not n.get("escalation")][:6]
    headlines = [{"title": n.get("title"), "link": n.get("link"), "source": n.get("source"),
                  "t": iso(n.get("published_utc")), "esc": bool(n.get("escalation"))} for n in picks]

    statements = [{"source": n.get("source"), "kind": n.get("kind"), "affil": n.get("affil"),
                   "platform": n.get("platform"), "point": n.get("point"), "link": n.get("link"),
                   "topics": n.get("topics") or [], "t": iso(n.get("published_utc"))}
                  for n in (brief.get("statements") or [])[:40]]

    payload = {
        "generated": datetime.now(timezone.utc).isoformat(),
        "live": bool(meta.get("live")),
        "count": meta.get("count", len(zones)),
        "window_h": meta.get("lookback_hours", 24),
        "by_layer": [{"en": k, "fa": fa_names.get(k, k), "n": v}
                     for k, v in sorted((meta.get("by_layer") or {}).items(), key=lambda x: -x[1])],
        "level": brief.get("level"),
        "ind": brief.get("indicators"),
        "odds": [dict(r, deadline_iso=deadline_iso(r.get("deadline"))) for r in (brief.get("odds") or {}).get("rows", [])],
        "odds_error": (brief.get("odds") or {}).get("error"),
        "alerts": alerts,
        "news": headlines,
        "statements": statements,
        "ai": (brief.get("ai") or {}).get("points") or [],
        "ai_model": (brief.get("ai") or {}).get("model"),
        "has_map": has_map,
        "telegram": TELEGRAM,
        "channel": CHANNEL,
    }
    blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    with open(os.path.join(SITE, "template.html"), encoding="utf-8") as f:
        page = f.read().replace("__DATA__", blob)
    shutil.copytree(os.path.join(SITE, "vendor"), os.path.join(PUB, "vendor"), dirs_exist_ok=True)
    with open(os.path.join(PUB, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    # Small file the open page polls to learn that newer data is published
    with open(os.path.join(PUB, "data", "version.json"), "w", encoding="utf-8") as f:
        json.dump({"generated": payload["generated"]}, f)
    print(f"Built public/index.html ({len(zones)} alerts, level {brief.get('level')}, {len(headlines)} headlines)")


if __name__ == "__main__":
    main()
