"""Build the GitHub Pages dashboard in ./public.

public/index.html  - dashboard: escalation level, alert counts, latest alerts, headlines, live map
public/map.html    - the self-contained map (mesh_map_offline.html)
public/data/*.json - the raw data behind the page
"""
import html
import json
import os
import shutil
from datetime import datetime, timezone

import pytz

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
PUB = os.path.join(BASE, "public")
TEHRAN = pytz.timezone("Asia/Tehran")
TELEGRAM = "https://t.me/urbantransitmesh"

LEVEL_STYLE = {
    "Low": ("#2e7d32", "پایین"),
    "Elevated": ("#f9a825", "افزایش‌یافته"),
    "High": ("#ef6c00", "بالا"),
    "Severe": ("#c62828", "بحرانی"),
}


def load(name, default):
    try:
        with open(os.path.join(DATA, name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def tehran(ts):
    try:
        t = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        return t.astimezone(TEHRAN).strftime("%b %d, %H:%M")
    except Exception:
        return ""


def esc(v):
    return html.escape(str(v or ""))


def main():
    os.makedirs(os.path.join(PUB, "data"), exist_ok=True)
    zones = load("active_zones.json", [])
    meta = load("scrape_meta.json", {})
    brief = load("brief.json", {})

    for name in ("active_zones.json", "scrape_meta.json", "brief.json"):
        src = os.path.join(DATA, name)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(PUB, "data", name))
    map_src = os.path.join(BASE, "mesh_map_offline.html")
    has_map = os.path.exists(map_src)
    if has_map:
        shutil.copy(map_src, os.path.join(PUB, "map.html"))
    if os.path.exists(os.path.join(BASE, "alert_map.png")):
        shutil.copy(os.path.join(BASE, "alert_map.png"), os.path.join(PUB, "alert_map.png"))

    now_teh = datetime.now(timezone.utc).astimezone(TEHRAN).strftime("%Y-%m-%d %H:%M")

    # Escalation card
    level = brief.get("level")
    if level in LEVEL_STYLE:
        color, fa = LEVEL_STYLE[level]
        why = "".join(f"<li>{esc(w)}</li>" for w in brief.get("why", []))
        level_html = f"""
        <section class="card level" style="border-color:{color}">
          <div class="lvl-head"><span class="dot" style="background:{color}"></span>
            <div><div class="lvl">Escalation level: <b style="color:{color}">{esc(level)}</b></div>
            <div class="fa" dir="rtl">سطح تنش: <b style="color:{color}">{fa}</b></div></div></div>
          <ul class="why">{why}</ul>
          <p class="muted">An indicator, not a prediction. It compares the last 24 hours of field reports reports with the previous 6-day average, plus how trusted outlets are reporting. <span dir="rtl">این شاخص پیش‌بینی نیست.</span></p>
        </section>"""
    else:
        level_html = '<section class="card"><p class="muted">Escalation level unavailable for this update.</p></section>'

    # Counts by type
    chips = "".join(
        f'<span class="chip">{esc(k)} <b>{v}</b></span>'
        for k, v in sorted((meta.get("by_layer") or {}).items(), key=lambda x: -x[1])
    )

    # Latest alerts
    zones_sorted = sorted(zones, key=lambda z: str(z.get("created_at", "")), reverse=True)[:20]
    rows = []
    for z in zones_sorted:
        place = ", ".join(x for x in (z.get("city"), z.get("province")) if x)
        desc_en = esc((z.get("description_en") or "").split("\n")[0])
        desc_fa = esc((z.get("description_fa") or "").split("\n")[0])
        rows.append(f"""
        <li class="alert">
          <div class="a-top"><span class="tag" style="background:{esc(z.get('color', '#888'))}">{esc(z.get('zone_name'))}</span>
          <span class="muted">{tehran(z.get('created_at'))}</span></div>
          <div class="place">{esc(place)}</div>
          <div>{desc_en}</div>
          {f'<div class="fa" dir="rtl">{desc_fa}</div>' if desc_fa else ''}
        </li>""")
    alerts_html = "".join(rows) or '<li class="muted">No alerts in the last 24 hours.</li>'

    # Headlines
    news = brief.get("news", [])
    picks = [n for n in news if n.get("escalation")][:8] + [n for n in news if not n.get("escalation")][:4]
    news_html = "".join(
        f'<li><a href="{esc(n.get("link"))}" target="_blank" rel="noopener">{esc(n.get("title"))}</a>'
        f'<div class="muted">{esc(n.get("source"))} · {tehran(n.get("published_utc"))}</div></li>'
        for n in picks
    ) or '<li class="muted">No Iran headlines in the last 24 hours.</li>'

    map_html = (
        '<iframe src="map.html" title="Alert map" loading="lazy"></iframe>'
        '<div class="links"><a href="map.html" target="_blank">Open full map</a>'
        '<a href="map.html" download="iran_transit_mesh_map.html">Download map file</a></div>'
        if has_map else '<p class="muted">Map unavailable for this update.</p>'
    )

    page = f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="900">
<title>Iran Transit Mesh · Live safety map</title>
<meta name="description" content="Hourly civilian-safety map for Iran from field reports reports, with a daily news brief.">
<style>
:root{{--bg:#0f1115;--card:#171a21;--line:#262b36;--text:#e8eaed;--muted:#9aa0a6;--accent:#4fc3f7}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif}}
header,main,footer{{max-width:1100px;margin:0 auto;padding:16px}}
header h1{{margin:0;font-size:24px}}header .fa{{font-size:18px;color:var(--muted)}}
.updated{{color:var(--muted);font-size:13px;margin-top:4px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;margin-bottom:16px}}
.level{{border-width:2px}}.lvl-head{{display:flex;gap:12px;align-items:center}}.lvl{{font-size:20px}}
.dot{{width:18px;height:18px;border-radius:50%;flex:none}}.why{{margin:12px 0;padding-left:20px}}
.muted{{color:var(--muted);font-size:13px}}.fa{{font-family:Tahoma,"Vazirmatn",sans-serif}}
h2{{font-size:17px;margin:0 0 12px}}
iframe{{width:100%;height:65vh;min-height:380px;border:0;border-radius:10px;background:#222}}
.links{{display:flex;gap:16px;margin-top:8px;flex-wrap:wrap}}a{{color:var(--accent)}}
.chip{{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:3px 10px;margin:0 6px 6px 0;font-size:13px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}@media(max-width:800px){{.grid{{grid-template-columns:1fr}}}}
ul.list{{list-style:none;margin:0;padding:0}}ul.list li{{padding:10px 0;border-top:1px solid var(--line)}}ul.list li:first-child{{border-top:0}}
.a-top{{display:flex;justify-content:space-between;gap:8px;align-items:center}}
.tag{{color:#000;font-size:12px;font-weight:600;border-radius:6px;padding:1px 8px}}.place{{font-weight:600;margin-top:4px}}
footer{{color:var(--muted);font-size:13px;padding-bottom:40px}}
</style></head>
<body>
<header>
  <h1>Iran Transit Mesh</h1>
  <div class="fa" dir="rtl">نقشه ایمنی شهروندی ایران</div>
  <div class="updated">Updated {now_teh} Tehran time · refreshes hourly · {meta.get('count', len(zones))} reports in the last 24 hours</div>
</header>
<main>
  {level_html}
  <section class="card"><h2>Live map</h2>{map_html}</section>
  <section class="card"><h2>Last 24 hours by type</h2>{chips or '<span class="muted">No data</span>'}</section>
  <div class="grid">
    <section class="card"><h2>Latest reports</h2><ul class="list">{alerts_html}</ul></section>
    <section class="card"><h2>Top headlines</h2><ul class="list">{news_html}</ul></section>
  </div>
</main>
<footer>
  Reports from <a href="" target="_blank" rel="noopener">field reports</a>; most are unverified citizen and field reports.
  Headlines from Al Jazeera, BBC Persian, BBC News, Reuters, AP, news outlet and DW.
  Get updates on <a href="{TELEGRAM}" target="_blank" rel="noopener">Telegram @urbantransitmesh</a> ·
  <a href="data/active_zones.json">raw data</a>
</footer>
</body></html>"""
    with open(os.path.join(PUB, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Built public/index.html ({len(zones)} alerts, level {level}, {len(picks)} headlines)")


if __name__ == "__main__":
    main()
