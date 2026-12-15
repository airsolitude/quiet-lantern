"""Build the GitHub Pages dashboard in ./public.

public/index.html  - dashboard (English / Persian), rendered client-side from an embedded data block
public/map.html    - the self-contained map (mesh_map_offline.html)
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

    fa_names = {z.get("zone_name"): z.get("zone_name_fa") for z in zones if z.get("zone_name_fa")}
    alerts = [{
        "type": z.get("zone_name") or "", "type_fa": z.get("zone_name_fa") or "",
        "color": z.get("color") or "#8a8f98",
        "place": ", ".join(x for x in (z.get("city"), z.get("province")) if x),
        "en": first_line(z.get("description_en")), "fa": first_line(z.get("description_fa")),
        "t": iso(z.get("created_at")), "verified": z.get("verified") == "verified",
    } for z in sorted(zones, key=lambda z: iso(z.get("created_at")), reverse=True)[:80]]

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
    page = TEMPLATE.replace("__DATA__", blob)
    with open(os.path.join(PUB, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Built public/index.html ({len(zones)} alerts, level {brief.get('level')}, {len(headlines)} headlines)")


TEMPLATE = r"""<!doctype html>
<html lang="en" dir="ltr"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="900">
<title>Quiet Lantern | Iran situational awareness</title>
<meta name="description" content="Open-source situational awareness for Iran: geolocated field reports reports, ground activity indicators and market-implied probabilities of renewed hostilities. Updated hourly.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&family=Vazirmatn:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root{--bg:#0b0d10;--panel:#111418;--line:#1f242b;--line2:#2a3038;--text:#e6e8eb;--dim:#8b929c;--faint:#5c636d;
--accent:#7aa2f7;--amber:#d9a441;--red:#d0604f;--green:#5fa87a;--r:10px;
--sans:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;--mono:"JetBrains Mono",ui-monospace,Menlo,monospace}
html[lang=fa]{--sans:Vazirmatn,Tahoma,sans-serif}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.55 var(--sans);-webkit-font-smoothing:antialiased}
a{color:inherit}.mono{font-family:var(--mono);font-feature-settings:"tnum"}.dim{color:var(--dim)}.faint{color:var(--faint)}
.wrap{max-width:1240px;margin:0 auto;padding:0 20px}
/* top bar */
.bar{position:sticky;top:0;z-index:10;background:rgba(11,13,16,.86);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.bar .wrap{display:flex;align-items:center;gap:20px;height:56px}
.brand{font-weight:600;letter-spacing:.02em;white-space:nowrap}.brand small{display:block;font-weight:400;font-size:11px;color:var(--dim);letter-spacing:.04em;text-transform:uppercase}
html[lang=fa] .brand small{text-transform:none;letter-spacing:0}
.clocks{display:flex;gap:18px;margin-inline-start:auto;font-size:12px}.clocks div{white-space:nowrap}.clocks b{font-weight:500;color:var(--text)}
.seg{display:inline-flex;border:1px solid var(--line2);border-radius:8px;padding:2px}
.seg button{all:unset;cursor:pointer;padding:3px 10px;border-radius:6px;font-size:12px;color:var(--dim)}
.seg button[aria-pressed=true]{background:var(--line2);color:var(--text)}
@media(max-width:760px){.clocks .utc,.clocks .greg{display:none}}
/* status */
.status{display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px;padding:18px 0 6px;font-size:13px}
.pill{display:inline-flex;align-items:center;gap:8px;border:1px solid var(--line2);border-radius:999px;padding:3px 12px}
.dot{width:7px;height:7px;border-radius:50%;background:var(--green);box-shadow:0 0 0 0 rgba(95,168,122,.6);animation:p 2.4s infinite}
.pill.stale .dot{background:var(--amber);animation:none}.pill.off .dot{background:var(--red);animation:none}
@keyframes p{70%{box-shadow:0 0 0 6px rgba(95,168,122,0)}100%{box-shadow:0 0 0 0 rgba(95,168,122,0)}}
/* panels */
.grid{display:grid;gap:14px;margin:14px 0}.g4{grid-template-columns:repeat(4,1fr)}.g2{grid-template-columns:1.15fr .85fr}
@media(max-width:980px){.g4{grid-template-columns:repeat(2,1fr)}.g2{grid-template-columns:1fr}}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:var(--r);padding:16px 18px;min-width:0}
.ph{display:flex;align-items:baseline;justify-content:space-between;gap:10px;margin-bottom:12px}
.ph h2{margin:0;font-size:12px;font-weight:600;color:var(--dim);text-transform:uppercase;letter-spacing:.08em}
html[lang=fa] .ph h2{text-transform:none;letter-spacing:0;font-size:13px}
.kpi .v{font:500 28px/1.1 var(--mono);margin:6px 0 4px}.kpi .l{font-size:12px;color:var(--dim)}.kpi .s{font-size:12px;color:var(--faint)}
/* odds */
.otable{width:100%;border-collapse:collapse}.otable th{font-size:11px;font-weight:500;color:var(--faint);text-align:start;padding:0 0 8px;text-transform:uppercase;letter-spacing:.06em}
.otable td{padding:10px 0;border-top:1px solid var(--line);vertical-align:middle}
.otable td.p{width:34%;padding-inline-end:14px}
.meter{display:flex;align-items:center;gap:10px;text-decoration:none}
.meter .n{font:500 18px var(--mono);min-width:3.2em}.meter .track{flex:1;height:4px;background:var(--line2);border-radius:2px;overflow:hidden}
.meter .fill{height:100%;border-radius:2px}.meter .d{font-size:11px;color:var(--faint);white-space:nowrap}
.meter:hover .n{text-decoration:underline}
.note{font-size:12px;color:var(--faint);margin:12px 0 0}
/* map + feed */
.mapbox{position:relative;border-radius:8px;overflow:hidden;border:1px solid var(--line);background:#15191e}
.mapbox iframe{display:block;width:100%;height:560px;border:0}
.tools{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px}
.chip{all:unset;cursor:pointer;font-size:12px;border:1px solid var(--line2);border-radius:999px;padding:2px 10px;color:var(--dim);display:inline-flex;gap:6px;align-items:center}
.chip i{width:6px;height:6px;border-radius:50%;display:inline-block}.chip[aria-pressed=true]{color:var(--text);border-color:var(--dim)}
.search{all:unset;width:100%;font-size:13px;border:1px solid var(--line2);border-radius:8px;padding:6px 10px;margin-bottom:10px;box-sizing:border-box}
.feed{list-style:none;margin:0;padding:0;max-height:470px;overflow:auto}
.feed li{padding:10px 0;border-top:1px solid var(--line)}.feed li:first-child{border-top:0}
.row1{display:flex;justify-content:space-between;gap:8px;font-size:12px}.tp{display:inline-flex;gap:6px;align-items:center;color:var(--dim)}
.tp i{width:6px;height:6px;border-radius:50%}.place{font-weight:500;margin-top:2px}.desc{color:var(--dim);font-size:13px}
.ver{font-size:10px;border:1px solid var(--line2);border-radius:4px;padding:0 5px;color:var(--green);margin-inline-start:6px}
.links{display:flex;gap:16px;margin-top:10px;font-size:12px}.links a{color:var(--accent);text-decoration:none}
/* headlines */
.news{list-style:none;margin:0;padding:0}.news li{display:grid;grid-template-columns:74px 1fr;gap:12px;padding:10px 0;border-top:1px solid var(--line)}
.news li:first-child{border-top:0}.news a{text-decoration:none}.news a:hover{text-decoration:underline}.news .src{font-size:12px;color:var(--faint)}
.aip{margin:0;padding-inline-start:20px}.aip li{padding:8px 0;border-top:1px solid var(--line)}.aip li:first-child{border-top:0}
.aip .refs{display:flex;flex-wrap:wrap;gap:6px;margin-top:4px}.aip .refs a{font-size:11px;color:var(--accent);text-decoration:none;border:1px solid var(--line2);border-radius:4px;padding:0 6px}
.st{max-height:520px;overflow:auto}.st .pt{display:block}.st .k{font-size:10px;color:var(--dim);border:1px solid var(--line2);border-radius:4px;padding:0 5px;margin-inline-end:6px;text-transform:uppercase;letter-spacing:.04em}
html[lang=fa] .st .k{text-transform:none;letter-spacing:0}.st .k.official{color:var(--accent)}.st .k.state_media{color:var(--amber)}
.tag{font-size:10px;color:var(--amber);border:1px solid rgba(217,164,65,.4);border-radius:4px;padding:0 5px;margin-inline-start:6px}
/* breakdown */
.bars{display:grid;gap:8px}.bars .r{display:grid;grid-template-columns:1fr 46px;gap:10px;align-items:center;font-size:13px}
.bars .t{height:3px;background:var(--line2);border-radius:2px;margin-top:4px}.bars .t span{display:block;height:100%;background:var(--accent);border-radius:2px}
details{border-top:1px solid var(--line);padding:14px 0}summary{cursor:pointer;color:var(--dim);font-size:13px}
details p,details li{color:var(--dim);font-size:13px;max-width:900px}
footer{border-top:1px solid var(--line);margin-top:24px;padding:18px 0 40px;font-size:12px;color:var(--faint)}footer a{color:var(--dim)}
.empty{color:var(--faint);font-size:13px;padding:8px 0}
</style></head>
<body>
<div class="bar"><div class="wrap">
  <div class="brand">Quiet Lantern<small data-i="tagline"></small></div>
  <div class="clocks mono">
    <div class="greg dim"><span id="dg"></span></div>
    <div class="dim"><span id="dj"></span></div>
    <div><span class="faint">IRST</span> <b id="ct"></b></div>
    <div class="utc"><span class="faint">UTC</span> <b id="cu"></b></div>
  </div>
  <div class="seg" role="group" aria-label="Language"><button data-l="en">EN</button><button data-l="fa">FA</button></div>
</div></div>

<main class="wrap">
  <div class="status">
    <span class="pill" id="pill"><span class="dot"></span><span id="pillt"></span></span>
    <span class="dim" id="upd"></span>
  </div>

  <div class="grid g4" id="kpis"></div>

  <div class="grid g2">
    <section class="panel">
      <div class="ph"><h2 data-i="odds_h"></h2><span class="faint" style="font-size:12px" data-i="odds_src"></span></div>
      <div id="odds"></div>
      <p class="note" data-i="odds_note"></p>
    </section>
    <section class="panel">
      <div class="ph"><h2 data-i="ind_h"></h2><span class="mono" id="lvl"></span></div>
      <div id="ind"></div>
      <p class="note" data-i="ind_note"></p>
    </section>
  </div>

  <div class="grid g2">
    <section class="panel">
      <div class="ph"><h2 data-i="map_h"></h2></div>
      <div id="map"></div>
    </section>
    <section class="panel">
      <div class="ph"><h2 data-i="feed_h"></h2><span class="faint mono" id="feedn"></span></div>
      <input class="search" id="q" type="search">
      <div class="tools" id="chips"></div>
      <ul class="feed" id="feed"></ul>
    </section>
  </div>

  <section class="panel" id="aibox" style="margin:14px 0;display:none">
    <div class="ph"><h2 data-i="ai_h"></h2><span class="faint" style="font-size:12px" data-i="ai_src"></span></div>
    <ol class="aip" id="ai"></ol>
    <p class="note" id="ainote"></p>
  </section>

  <section class="panel" style="margin:14px 0">
    <div class="ph"><h2 data-i="st_h"></h2><span class="faint mono" id="stn"></span></div>
    <div class="tools" id="stchips"></div>
    <ul class="news st" id="st"></ul>
    <p class="note" data-i="st_note"></p>
  </section>

  <div class="grid g2">
    <section class="panel"><div class="ph"><h2 data-i="news_h"></h2></div><ul class="news" id="news"></ul></section>
    <section class="panel"><div class="ph"><h2 data-i="types_h"></h2></div><div class="bars" id="types"></div></section>
  </div>

  <details><summary data-i="method_h"></summary><div id="method"></div></details>
</main>
<footer><div class="wrap" id="foot"></div></footer>
<noscript><p class="wrap">JavaScript is required to render this dashboard. Raw data: <a href="data/active_zones.json">data/active_zones.json</a></p></noscript>

<script>
const D = __DATA__;
const T = {
 en:{tagline:"Iran situational awareness",live:"Live",stale:"Delayed",off:"No live feed",updated:"Data compiled",ago:"ago",
  k_reports:"Reports",k_reports_s:"field reports, last {h}h",k_kin:"Kinetic reports",k_kin_s:"6-day mean {b}/day ({r}x)",
  k_evac:"Evacuation notices",k_notam:"Airspace notices",k_24:"last 24h",
  odds_h:"Probability of renewed hostilities",odds_src:"Market-implied",pair:"Pair",d7:"7 days",d30:"30 days",by:"by",
  odds_note:"Derived from Polymarket ceasefire contracts: probability = 1 - price of Yes, using the contract closest to each horizon with at least $5,000 volume. Market-implied estimate, not a forecast. Select a value to open its contract.",
  odds_na:"Unavailable this cycle.",
  ind_h:"Ground activity indicator",ind_note:"Rule-based score comparing the last 24 hours of reports with the prior 6-day mean, plus headline tone. Descriptive, not predictive.",
  i_kin:"Kinetic reports (24h)",i_base:"6-day daily mean",i_ratio:"Ratio to baseline",i_evac:"Evacuation notices",i_notam:"Airspace notices",i_tone:"Headline tone",i_tone_v:"{e} escalatory / {d} de-escalatory of {n}",
  map_h:"Geolocated reports",map_open:"Open full map",map_dl:"Download offline map (HTML)",map_na:"Map unavailable for this cycle.",
  feed_h:"Report feed",search:"Filter by place or text",all:"All",verified:"verified",feed_none:"No reports match.",
  ai_h:"Key developments",ai_src:"AI-assisted, sources cited",ai_note:"Synthesised by a language model ({m}) from the cited items only. Claims remain those of their sources; verify against the linked originals.",
  st_h:"Statements and OSINT",st_none:"No conflict-relevant statements or OSINT posts in the window.",
  st_note:"Key points are the lead text of each post, unedited, filtered for relevance to the conflict. Window: 24 hours, 72 hours for official channels. Claims are the source's own and unverified. Party media (Iranian state, IRGC-affiliated, IDF) reflects that party's position.",
  kind:{official:"Official",osint:"OSINT",state_media:"Party media"},topic:{military:"military",diplomacy:"diplomacy",nuclear:"nuclear",economic:"economic"},
  news_h:"Key reporting (24h)",esc:"escalatory",news_none:"No Iran-related reporting in the window.",
  types_h:"Reports by type (24h)",
  method_h:"Methodology and sources",
  method:"<p>Reports are pulled hourly from the public field reports API. Most are citizen and field reports and are not independently verified; items marked verified are verified by the source.</p><p>The ground activity indicator counts attack, strike, field and maritime reports in the last 24 hours against the mean of the previous six days, adds evacuation and airspace notices, and adjusts for the tone of Iran-related headlines from Al Jazeera, BBC, BBC Persian, Reuters, AP, news outlet and DW. Levels: Low, Elevated, High, Severe.</p><p>Probabilities of renewed hostilities are read from Polymarket's public ceasefire contracts (US–Iran and Israel–Iran). They reflect traders' pricing and can move quickly; they are not an assessment by this project.</p><p>Statements and OSINT: official channels (White House, Truth Social via the trumpstruth.org archive, US Department of War, Kremlin, UK Government, UN, IAEA), party media (IRNA, Press TV, Fars, IDF) and open-source monitoring accounts on Telegram, Bluesky and, when reachable, X's public embed (CTP-ISW, ISW, Bellingcat, GeoConfirmed, OSINTdefender, Aurora Intel, Faytuks and others). Posts are kept when they mention Iran or a regional actor together with a conflict term; the key point is the post's own lead text, with links, hashtags and emoji removed. No AI summarisation is applied.</p>",
  foot:"Source data: <a href='' target='_blank' rel='noopener'>field reports</a>, news wires, Polymarket. Updates: <a href='{tg}' target='_blank' rel='noopener'>Telegram {ch}</a>. Raw data: <a href='data/active_zones.json'>reports</a>, <a href='data/brief.json'>brief</a>.",
  lv:{Low:"LOW",Elevated:"ELEVATED",High:"HIGH",Severe:"SEVERE"},min:"min",h:"h",d:"d",now:"just now"},
 fa:{tagline:"پایش وضعیت ایران",live:"زنده",stale:"با تأخیر",off:"بدون داده زنده",updated:"به‌روزرسانی داده",ago:"پیش",
  k_reports:"گزارش‌ها",k_reports_s:"گزارش‌های میدانی، {h} ساعت گذشته",k_kin:"گزارش‌های درگیری",k_kin_s:"میانگین ۶ روز: {b} در روز ({r} برابر)",
  k_evac:"هشدارهای تخلیه",k_notam:"اطلاعیه‌های حریم هوایی",k_24:"۲۴ ساعت گذشته",
  odds_h:"احتمال ازسرگیری درگیری",odds_src:"برآورد بازار",pair:"طرفین",d7:"۷ روز",d30:"۳۰ روز",by:"تا",
  odds_note:"برگرفته از قراردادهای آتش‌بس در پلی‌مارکت: احتمال = ۱ منهای قیمت «بله»، بر اساس نزدیک‌ترین قرارداد به هر بازه با حداقل ۵٬۰۰۰ دلار حجم. برآورد بازار است، نه پیش‌بینی. برای دیدن قرارداد روی عدد بزنید.",
  odds_na:"در این دوره در دسترس نیست.",
  ind_h:"شاخص فعالیت میدانی",ind_note:"امتیاز قاعده‌محور: مقایسه گزارش‌های ۲۴ ساعت گذشته با میانگین ۶ روز قبل، به‌علاوه لحن سرخط‌ها. توصیفی است، نه پیش‌بینی.",
  i_kin:"گزارش‌های درگیری (۲۴ ساعت)",i_base:"میانگین روزانه ۶ روز",i_ratio:"نسبت به میانگین",i_evac:"هشدارهای تخلیه",i_notam:"اطلاعیه‌های حریم هوایی",i_tone:"لحن سرخط‌ها",i_tone_v:"{e} تنش‌زا / {d} کاهش تنش از {n}",
  map_h:"گزارش‌های مکان‌یابی‌شده",map_open:"باز کردن نقشه کامل",map_dl:"دانلود نقشه آفلاین (HTML)",map_na:"نقشه در این دوره در دسترس نیست.",
  feed_h:"فهرست گزارش‌ها",search:"جستجو بر اساس مکان یا متن",all:"همه",verified:"تأییدشده",feed_none:"گزارشی یافت نشد.",
  ai_h:"تحولات کلیدی",ai_src:"با کمک هوش مصنوعی، با ذکر منبع",ai_note:"جمع‌بندی توسط مدل زبانی ({m}) و فقط بر اساس موارد ذکرشده. ادعاها متعلق به منابع‌اند؛ با متن اصلی مقایسه کنید.",
  st_h:"بیانیه‌ها و اوسینت",st_none:"بیانیه یا پست اوسینت مرتبطی در این بازه نیست.",
  st_note:"نکات کلیدی، متن آغازین هر پست بدون ویرایش است که بر اساس ارتباط با درگیری گزینش شده. بازه: ۲۴ ساعت، و ۷۲ ساعت برای کانال‌های رسمی. ادعاها متعلق به منبع و تأییدنشده‌اند. رسانه‌های وابسته (رسانه دولتی ایران، وابسته به سپاه، ارتش اسرائیل) موضع همان طرف را بازتاب می‌دهند.",
  kind:{official:"رسمی",osint:"اوسینت",state_media:"رسانه وابسته"},topic:{military:"نظامی",diplomacy:"دیپلماسی",nuclear:"هسته‌ای",economic:"اقتصادی"},
  news_h:"اخبار کلیدی (۲۴ ساعت)",esc:"تنش‌زا",news_none:"خبری درباره ایران در این بازه نیست.",
  types_h:"گزارش‌ها بر اساس نوع (۲۴ ساعت)",
  method_h:"روش‌شناسی و منابع",
  method:"<p>گزارش‌ها هر ساعت از API عمومی گزارش‌های میدانی دریافت می‌شوند. بیشتر آن‌ها گزارش‌های شهروندی و میدانی‌اند و به‌طور مستقل تأیید نشده‌اند؛ موارد «تأییدشده» توسط خود منبع تأیید شده‌اند.</p><p>شاخص فعالیت میدانی تعداد گزارش‌های حمله، اصابت، میدانی و دریایی در ۲۴ ساعت گذشته را با میانگین شش روز قبل مقایسه می‌کند، هشدارهای تخلیه و اطلاعیه‌های حریم هوایی را می‌افزاید و لحن سرخط‌های مرتبط با ایران را در نظر می‌گیرد. سطوح: پایین، افزایش‌یافته، بالا، بحرانی.</p><p>احتمال ازسرگیری درگیری از قراردادهای عمومی آتش‌بس در پلی‌مارکت (آمریکا–ایران و اسرائیل–ایران) خوانده می‌شود. این ارقام قیمت‌گذاری معامله‌گران است و ارزیابی این پروژه نیست.</p><p>بیانیه‌ها و اوسینت: کانال‌های رسمی (کاخ سفید، تروث سوشال از طریق آرشیو trumpstruth.org، وزارت جنگ آمریکا، کرملین، دولت بریتانیا، سازمان ملل، آژانس بین‌المللی انرژی اتمی)، رسانه‌های وابسته به طرفین (ایرنا، پرس‌تی‌وی، فارس، ارتش اسرائیل) و حساب‌های پایش منابع باز در تلگرام، بلواسکای و در صورت دسترسی، نسخه عمومی ایکس. پست‌هایی نگه داشته می‌شوند که به ایران یا یک بازیگر منطقه‌ای همراه با یک واژه درگیری اشاره کنند؛ نکته کلیدی متن آغازین خود پست است و هیچ خلاصه‌سازی هوش مصنوعی انجام نمی‌شود.</p>",
  foot:"منابع: <a href='' target='_blank' rel='noopener'>گزارش‌های میدانی</a>، خبرگزاری‌ها، پلی‌مارکت. کانال تلگرام: <a href='{tg}' target='_blank' rel='noopener'>{ch}</a>. داده خام: <a href='data/active_zones.json'>گزارش‌ها</a>، <a href='data/brief.json'>خلاصه</a>.",
  lv:{Low:"پایین",Elevated:"افزایش‌یافته",High:"بالا",Severe:"بحرانی"},min:"دقیقه",h:"ساعت",d:"روز",now:"لحظاتی"}
};
const PAIR_FA={"US–Iran":"آمریکا–ایران","Israel–Iran":"اسرائیل–ایران"};
let L = localStorage.getItem("utm_lang") || ((navigator.language||"").startsWith("fa") ? "fa" : "en");
let FILTER = null, SFILTER = null;
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const t = (k, v={}) => (T[L][k] ?? k).replace(/\{(\w+)\}/g, (_, x) => v[x] ?? "");
const num = n => new Intl.NumberFormat(L === "fa" ? "fa-IR" : "en-US").format(n);
const fmtTime = (iso, opt) => iso ? new Intl.DateTimeFormat(L === "fa" ? "fa-IR-u-ca-persian" : "en-GB", {timeZone:"Asia/Tehran", ...opt}).format(new Date(iso)) : "";
function ago(iso){ const m=Math.round((Date.now()-new Date(iso))/60000); if(isNaN(m))return "";
  if(m<1)return t("now"); if(m<60)return num(m)+" "+t("min")+" "+t("ago"); const h=Math.round(m/60);
  if(h<48)return num(h)+" "+t("h")+" "+t("ago"); return num(Math.round(h/24))+" "+t("d")+" "+t("ago"); }
const pct = p => L==="fa" ? num(p)+"٪" : p+"%";
const pcol = p => p >= 50 ? "var(--red)" : p >= 25 ? "var(--amber)" : "var(--accent)";

function clocks(){ const n=new Date();
  $("ct").textContent=new Intl.DateTimeFormat("en-GB",{timeZone:"Asia/Tehran",hour:"2-digit",minute:"2-digit",second:"2-digit"}).format(n);
  $("cu").textContent=new Intl.DateTimeFormat("en-GB",{timeZone:"UTC",hour:"2-digit",minute:"2-digit"}).format(n);
  $("dg").textContent=new Intl.DateTimeFormat("en-GB",{timeZone:"Asia/Tehran",weekday:"short",day:"2-digit",month:"short",year:"numeric"}).format(n);
  $("dj").textContent=new Intl.DateTimeFormat("fa-IR-u-ca-persian",{timeZone:"Asia/Tehran",day:"numeric",month:"long",year:"numeric"}).format(n); }

function render(){
  document.documentElement.lang=L; document.documentElement.dir=L==="fa"?"rtl":"ltr";
  if(!$("map").dataset.done){ $("map").dataset.done=1;
    $("map").innerHTML=D.has_map?`<div class="mapbox"><iframe src="map.html" title="Map" loading="lazy"></iframe></div><div class="links"><a href="map.html" target="_blank" data-i="map_open"></a><a href="map.html" download="quiet_lantern_map.html" data-i="map_dl"></a></div>`:`<div class="empty" data-i="map_na"></div>`; }
  document.querySelectorAll("[data-i]").forEach(e=>e.textContent=t(e.dataset.i));
  document.querySelectorAll(".seg button").forEach(b=>b.setAttribute("aria-pressed", b.dataset.l===L));
  $("q").placeholder=t("search");

  status();

  // KPIs
  const I=D.ind||{};
  const k=(l,v,s)=>`<div class="panel kpi"><div class="l">${l}</div><div class="v">${v}</div><div class="s">${s}</div></div>`;
  $("kpis").innerHTML=k(t("k_reports"),num(D.count),t("k_reports_s",{h:num(D.window_h)}))
    +k(t("k_kin"),I.kinetic24!=null?num(I.kinetic24):"–",I.kinetic24!=null?t("k_kin_s",{b:num(Math.round(I.kinetic_base)),r:num(I.ratio)}):"")
    +k(t("k_evac"),I.evac24!=null?num(I.evac24):"–",t("k_24"))
    +k(t("k_notam"),I.notam24!=null?num(I.notam24):"–",t("k_24"));

  // odds
  const pairs={}; D.odds.forEach(r=>(pairs[r.pair]=pairs[r.pair]||{})[r.horizon]=r);
  const cell=r=>r?`<a class="meter" href="${esc(r.url)}" target="_blank" rel="noopener"><span class="n" style="color:${pcol(r.pct)}">${pct(r.pct)}</span><span class="track"><span class="fill" style="width:${r.pct}%;background:${pcol(r.pct)}"></span></span></a><div class="d">${t("by")} ${r.deadline_iso?fmtTime(r.deadline_iso,{day:"numeric",month:"short",year:"numeric"}):esc(r.deadline)}</div>`:"–";
  $("odds").innerHTML=Object.keys(pairs).length?`<table class="otable"><tr><th>${t("pair")}</th><th>${t("d7")}</th><th>${t("d30")}</th></tr>`+
    Object.entries(pairs).map(([p,h])=>`<tr><td>${L==="fa"?(PAIR_FA[p]||p):p}</td><td class="p">${cell(h.week)}</td><td class="p">${cell(h.month)}</td></tr>`).join("")+"</table>"
    :`<div class="empty">${t("odds_na")}</div>`;

  // indicator
  $("lvl").textContent=D.level?(T[L].lv[D.level]||D.level):"–";
  $("lvl").style.color={Low:"var(--green)",Elevated:"var(--amber)",High:"var(--red)",Severe:"var(--red)"}[D.level]||"var(--dim)";
  const ir=(a,b)=>`<div class="r" style="display:flex;justify-content:space-between;padding:7px 0;border-top:1px solid var(--line)"><span class="dim">${a}</span><span class="mono">${b}</span></div>`;
  $("ind").innerHTML=D.ind?ir(t("i_kin"),num(I.kinetic24))+ir(t("i_base"),num(I.kinetic_base))+ir(t("i_ratio"),num(I.ratio)+"x")
    +ir(t("i_evac"),num(I.evac24))+ir(t("i_notam"),num(I.notam24))+ir(t("i_tone"),t("i_tone_v",{e:num(I.esc),d:num(I.deesc),n:num(I.headlines)})):`<div class="empty">–</div>`;

  // chips + feed
  $("chips").innerHTML=`<button class="chip" data-f="" aria-pressed="${!FILTER}">${t("all")} ${num(D.alerts.length)}</button>`+
    D.by_layer.map(b=>{const c=(D.alerts.find(a=>a.type===b.en)||{}).color||"#8a8f98";
      return `<button class="chip" data-f="${esc(b.en)}" aria-pressed="${FILTER===b.en}"><i style="background:${esc(c)}"></i>${esc(L==="fa"?b.fa:b.en)} ${num(b.n)}</button>`}).join("");
  document.querySelectorAll("#chips .chip").forEach(c=>c.onclick=()=>{FILTER=c.dataset.f||null;render();});
  feed();

  // AI key developments
  const AI=D.ai||[];
  $("aibox").style.display=AI.length?"":"none";
  $("ai").innerHTML=AI.map(p=>`<li>${esc(L==="fa"&&p.fa?p.fa:p.en)}<div class="refs">${p.sources.map(x=>`<a href="${esc(x.link)}" target="_blank" rel="noopener" dir="ltr">${esc(x.source.split(" (")[0])}</a>`).join("")}</div></li>`).join("");
  $("ainote").textContent=t("ai_note",{m:D.ai_model||""});

  // statements + OSINT
  const SS=D.statements||[], kinds=["official","osint","state_media"].filter(k=>SS.some(x=>x.kind===k));
  $("stchips").innerHTML=SS.length?`<button class="chip" data-f="" aria-pressed="${!SFILTER}">${t("all")} ${num(SS.length)}</button>`+
    kinds.map(k=>`<button class="chip" data-f="${k}" aria-pressed="${SFILTER===k}">${T[L].kind[k]} ${num(SS.filter(x=>x.kind===k).length)}</button>`).join(""):"";
  document.querySelectorAll("#stchips .chip").forEach(c=>c.onclick=()=>{SFILTER=c.dataset.f||null;render();});
  const srows=SS.filter(x=>!SFILTER||x.kind===SFILTER);
  $("stn").textContent=num(srows.length);
  const rtl=s=>/[\u0600-\u06FF]/.test(s||"");
  $("st").innerHTML=srows.length?srows.map(n=>`<li><span class="mono faint">${(Date.now()-new Date(n.t))>864e5?fmtTime(n.t,{day:"numeric",month:"short"})+" ":""}${fmtTime(n.t,{hour:"2-digit",minute:"2-digit"})}</span><div><a class="pt" href="${esc(n.link)}" target="_blank" rel="noopener" ${rtl(n.point)?'dir="rtl"':'dir="ltr"'}>${esc(n.point)}</a><div class="src"><span class="k ${esc(n.kind)}">${T[L].kind[n.kind]||esc(n.kind)}</span>${esc(n.source)} · ${esc(n.affil)}${(n.topics||[]).length?" · "+n.topics.map(x=>T[L].topic[x]||x).join(", "):""} · ${ago(n.t)}</div></div></li>`).join("")
    :`<li class="empty">${t("st_none")}</li>`;

  // news
  $("news").innerHTML=D.news.length?D.news.map(n=>`<li><span class="mono faint">${fmtTime(n.t,{hour:"2-digit",minute:"2-digit"})}</span><div><a href="${esc(n.link)}" target="_blank" rel="noopener">${esc(n.title)}</a><div class="src">${esc(n.source)}${n.esc?`<span class="tag">${t("esc")}</span>`:""} · ${ago(n.t)}</div></div></li>`).join("")
    :`<li class="empty">${t("news_none")}</li>`;

  // types
  const max=Math.max(1,...D.by_layer.map(b=>b.n));
  $("types").innerHTML=D.by_layer.map(b=>`<div class="r"><div>${esc(L==="fa"?b.fa:b.en)}<div class="t"><span style="width:${b.n/max*100}%"></span></div></div><span class="mono dim" style="text-align:end">${num(b.n)}</span></div>`).join("")||`<div class="empty">–</div>`;

  $("method").innerHTML=T[L].method;
  $("foot").innerHTML=t("foot",{tg:D.telegram,ch:D.channel});
}

function status(){
  const mins=(Date.now()-new Date(D.generated))/60000, pill=$("pill");
  pill.className="pill"+(!D.live?" off":mins>120?" stale":"");
  $("pillt").textContent=!D.live?t("off"):mins>120?t("stale"):t("live");
  $("upd").textContent=t("updated")+": "+fmtTime(D.generated,{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"})+" IRST · "+ago(D.generated);
}

function feed(){
  const q=$("q").value.trim().toLowerCase();
  const rows=D.alerts.filter(a=>(!FILTER||a.type===FILTER)&&(!q||(a.place+" "+a.en+" "+a.fa).toLowerCase().includes(q)));
  $("feedn").textContent=num(rows.length);
  $("feed").innerHTML=rows.length?rows.map(a=>`<li><div class="row1"><span class="tp"><i style="background:${esc(a.color)}"></i>${esc(L==="fa"&&a.type_fa?a.type_fa:a.type)}${a.verified?`<span class="ver">${t("verified")}</span>`:""}</span><span class="mono faint" title="${esc(a.t)}">${fmtTime(a.t,{hour:"2-digit",minute:"2-digit"})} · ${ago(a.t)}</span></div><div class="place">${esc(a.place)}</div><div class="desc" ${L==="fa"&&a.fa?'dir="rtl"':''}>${esc(L==="fa"&&a.fa?a.fa:a.en)}</div></li>`).join("")
    :`<li class="empty">${t("feed_none")}</li>`;
}

document.querySelectorAll(".seg button").forEach(b=>b.onclick=()=>{L=b.dataset.l;localStorage.setItem("utm_lang",L);render();});
$("q").addEventListener("input",feed);
clocks(); setInterval(clocks,1000); render(); setInterval(status,60000);
</script>
</body></html>"""


if __name__ == "__main__":
    main()
