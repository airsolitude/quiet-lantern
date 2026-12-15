import html
import json
import os

import folium

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _popup(zone):
    lines = [f"<b>{html.escape(zone.get('zone_name') or '')}</b>"]
    if zone.get("zone_name_fa"):
        lines[0] += f" | {html.escape(zone['zone_name_fa'])}"
    place = ", ".join(p for p in (zone.get("city"), zone.get("province")) if p)
    if place:
        lines.append(html.escape(place))
    if zone.get("description_en"):
        lines.append(html.escape(zone["description_en"]).replace("\n", "<br>"))
    if zone.get("description_fa"):
        lines.append(f'<div dir="rtl">{html.escape(zone["description_fa"]).replace(chr(10), "<br>")}</div>')
    meta = [m for m in (zone.get("verified"), zone.get("created_at")) if m]
    if meta:
        lines.append(f"<small>{html.escape(' · '.join(meta))}</small>")
    return folium.Popup("<br>".join(lines), max_width=320)


def generate_urban_mesh_map():
    mesh_map = folium.Map(location=[32.4279, 53.6880], zoom_start=5, tiles="OpenStreetMap")

    json_path = os.path.join(BASE_DIR, "data", "active_zones.json")
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            zones = json.load(f)
    except FileNotFoundError:
        print(f"Warning: {json_path} not found. Drawing empty map.")
        zones = []
    print(f"Loaded {len(zones)} alerts from {json_path}")

    groups = {}
    for zone in zones:
        name = zone.get("zone_name", "Alert")
        if name not in groups:
            groups[name] = folium.FeatureGroup(name=name, show=True).add_to(mesh_map)
        color = zone.get("color", "red")
        # Real danger area in metres when the source gives one
        if zone.get("danger_radius_m"):
            folium.Circle(
                location=[zone["lat"], zone["lon"]],
                radius=zone["danger_radius_m"],
                color=color, fill=True, fill_opacity=0.15, weight=1,
            ).add_to(groups[name])
        # Fixed-size marker (pixels) so points stay visible at country zoom
        folium.CircleMarker(
            location=[zone["lat"], zone["lon"]],
            radius=7 if zone.get("is_danger") else 5,
            color=color, fill=True, fill_color=color, fill_opacity=0.85, weight=1,
            tooltip=name,
            popup=_popup(zone),
        ).add_to(groups[name])

    # Optional context layer (hidden by default, so the snapshot shows alerts only)
    try:
        with open(os.path.join(BASE_DIR, "data", "traffic.json"), "r", encoding="utf-8") as f:
            traffic = json.load(f)
    except Exception:
        traffic = {}
    for key, title, color in (("aircraft", "Air traffic", "#1e88e5"), ("ships", "Ship traffic", "#00897b")):
        items = traffic.get(key) or []
        if not items:
            continue
        group = folium.FeatureGroup(name=f"{title} ({len(items)})", show=False).add_to(mesh_map)
        for t in items:
            bits = [t.get("type"), t.get("route")]
            if t.get("altitude_ft") is not None:
                bits.append(f"{t['altitude_ft']} ft")
            tip = html.escape(" · ".join([t.get("label") or ""] + [b for b in bits if b]))
            folium.CircleMarker(
                location=[t["lat"], t["lon"]], radius=3, color=color,
                fill=True, fill_opacity=0.8, weight=0, tooltip=tip,
            ).add_to(group)
        groups[title] = group

    if groups:
        folium.LayerControl(collapsed=False).add_to(mesh_map)

    # Status banner: no live data vs. a quiet period
    try:
        with open(os.path.join(BASE_DIR, "data", "scrape_meta.json"), "r", encoding="utf-8") as f:
            meta = json.load(f)
    except Exception:
        meta = {"live": False}
    banner = None
    if not meta.get("live"):
        banner = "No live data in this cycle | داده زنده‌ای در این دوره دریافت نشد"
    elif not zones:
        hrs = meta.get("lookback_hours", 24)
        banner = f"No alerts in the last {hrs}h | در {hrs} ساعت گذشته هشداری ثبت نشده"
    if banner:
        mesh_map.get_root().html.add_child(folium.Element(
            '<div style="position:fixed;bottom:20px;left:50%;transform:translateX(-50%);'
            'z-index:9999;background:rgba(17,20,24,.9);color:#e6e8eb;padding:8px 16px;border-radius:6px;'
            f'border:1px solid #2a3038;font:13px system-ui,sans-serif;">{banner}</div>'
        ))

    mesh_map.get_root().html.add_child(folium.Element(
        '<div style="position:fixed;bottom:4px;right:8px;z-index:9999;font:11px sans-serif;'
        'background:rgba(255,255,255,.8);padding:2px 6px;">Source: field reports () | Quiet Lantern</div>'
    ))

    output_filename = os.path.join(BASE_DIR, "mesh_map_base.html")
    mesh_map.save(output_filename)
    print(f"Generated base map: {output_filename}")


if __name__ == "__main__":
    generate_urban_mesh_map()
