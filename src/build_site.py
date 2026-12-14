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


def pct_color(p):
    return "#2e7d32" if p < 15 else "#f9a825" if p < 35 else "#ef6c00" if p < 60 else "#c62828"


def iso(ts):
    try:
        t = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).isoformat()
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
            <div><div class="lvl">On-the-ground activity: <b style="color:{color}">{esc(level)}</b></div>
            <div class="fa" dir="rtl">فعالیت میدانی: <b style="color:{color}">{fa}</b></div></div></div>
          <ul class="why">{why}</ul>
          <p class="muted">Not a prediction. It compares the last 24 hours of field reports reports with the previous 6-day average, plus how trusted outlets are reporting. <span dir="rtl">این شاخص پیش‌بینی نیست.</span></p>
        </section>"""
    else:
        level_html = '<section class="card"><p class="muted">Escalation level unavailable for this update.</p></section>'

    # Market odds card (Polymarket)
    odds = brief.get("odds") or {}
    if odds.get("rows"):
        cells = []
        for pair in dict.fromkeys(r["pair"] for r in odds["rows"]):
            rs = {r["horizon"]: r for r in odds["rows"] if r["pair"] == pair}
            fa = next(r["pair_fa"] for r in odds["rows"] if r["pair"] == pair)
            tiles = "".join(
                f'<a class="odd" href="{esc(rs[h]["url"])}" target="_blank" rel="noopener">'
                f'<div class="pct" style="color:{pct_color(rs[h]["pct"])}">{rs[h]["pct"]}%</div>'
                f'<div class="muted">within a {h}<br>by {esc(rs[h]["deadline"])}</div></a>'
                for h in ("week", "month") if h in rs)
            cells.append(f'<div class="pair"><div class="pname">{esc(pair)} <span class="fa" dir="rtl">{esc(fa)}</span></div><div class="odds">{tiles}</div></div>')
        odds_html = f"""
        <section class="card">
          <h2>Chance fighting resumes <span class="fa muted" dir="rtl">احتمال ازسرگیری جنگ</span></h2>
          <div class="pairs">{''.join(cells)}</div>
          <p class="muted">Crowd odds from Polymarket that each ceasefire breaks by that date. They're a market's estimate, not certainty. Tap a number to see its market. <span dir="rtl">برآورد بازار است، نه قطعیت.</span></p>
        </section>"""
    else:
        odds_html = f'<section class="card"><p class="muted">Market odds unavailable this update. {esc(odds.get("error", ""))}</p></section>'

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
          <span class="muted ago" data-t="{iso(z.get('created_at'))}">{tehran(z.get('created_at'))}</span></div>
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
        f'<div class="muted">{esc(n.get("source"))} · <span class="ago" data-t="{iso(n.get("published_utc"))}">{tehran(n.get("published_utc"))}</span></div></li>'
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
.pairs{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}@media(max-width:700px){{.pairs{{grid-template-columns:1fr}}}}
.pair{{border:1px solid var(--line);border-radius:12px;padding:12px}}.pname{{font-weight:600;margin-bottom:8px}}
.odds{{display:flex;gap:10px}}.odd{{flex:1;text-decoration:none;color:inherit;background:#0f1115;border-radius:10px;padding:10px;text-align:center}}
.pct{{font-size:34px;font-weight:700;line-height:1.1}}.stale{{color:#ffb74d;margin-top:4px}}
footer{{color:var(--muted);font-size:13px;padding-bottom:40px}}
</style></head>
<body>
<header>
  <h1>Iran Transit Mesh</h1>
  <div class="fa" dir="rtl">نقشه ایمنی شهروندی ایران</div>
  <div class="updated" id="upd" data-t="{datetime.now(timezone.utc).isoformat()}">Updated {now_teh} Tehran time · refreshes every 30 min · {meta.get('count', len(zones))} reports in the last 24 hours</div>
</header>
<main>
  {odds_html}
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
<script>
function ago(t){{const m=Math.round((Date.now()-new Date(t))/60000);if(isNaN(m))return null;
 if(m<1)return "just now";if(m<60)return m+" min ago";const h=Math.round(m/60);if(h<48)return h+" h ago";return Math.round(h/24)+" days ago";}}
document.querySelectorAll(".ago").forEach(e=>{{const a=ago(e.dataset.t);if(a)e.textContent=a+" · "+e.textContent;}});
const u=document.getElementById("upd");const mins=(Date.now()-new Date(u.dataset.t))/60000;
const a=ago(u.dataset.t);if(a)u.insertAdjacentHTML("afterbegin","<b>"+a+"</b> · ");
if(mins>120)u.insertAdjacentHTML("beforeend",'<div class="stale">This data is over 2 hours old. GitHub may have delayed the update.</div>');
</script>
</body></html>"""
    with open(os.path.join(PUB, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Built public/index.html ({len(zones)} alerts, level {level}, {len(picks)} headlines)")


if __name__ == "__main__":
    main()
