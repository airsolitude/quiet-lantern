"""Self-contained offline map (mesh_map_offline.html), sent to Telegram and offered on the page.

Everything the map needs is inside the one file: Leaflet, its styles, a vector base map
(country borders, Iran's provinces, lakes and major cities from Natural Earth and
geoBoundaries), and the reports. It renders with no network,
which matters because Telegram's in-app viewer and file:// pages cannot load
OpenStreetMap tiles (the tile servers require a referring site).
When a connection is available, a detailed street layer can be switched on.
"""
import html
import json
import os
from datetime import datetime, timezone

from build_site import make_alerts
from fmt import stamp

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENDOR = os.path.join(BASE, "site", "vendor")
OUT = os.path.join(BASE, "mesh_map_offline.html")

CITY_FA = {
    "Tehran": "تهران", "Mashhad": "مشهد", "Esfahan": "اصفهان", "Isfahan": "اصفهان", "Karaj": "کرج",
    "Tabriz": "تبریز", "Shiraz": "شیراز", "Ahvaz": "اهواز", "Qom": "قم", "Kermanshah": "کرمانشاه",
    "Urmia": "ارومیه", "Rasht": "رشت", "Zahedan": "زاهدان", "Kerman": "کرمان", "Hamadan": "همدان",
    "Yazd": "یزد", "Ardabil": "اردبیل", "Bandar Abbas": "بندرعباس", "Arak": "اراک", "Zanjan": "زنجان",
    "Sanandaj": "سنندج", "Qazvin": "قزوین", "Khorramabad": "خرم‌آباد", "Gorgan": "گرگان", "Sari": "ساری",
    "Bushehr": "بوشهر", "Birjand": "بیرجند", "Ilam": "ایلام", "Bojnurd": "بجنورد", "Semnan": "سمنان",
    "Yasuj": "یاسوج", "Shahr-e Kord": "شهرکرد", "Dezful": "دزفول", "Abadan": "آبادان", "Kashan": "کاشان",
    "Sabzewar": "سبزوار", "Neyshabur": "نیشابور", "Khomeini Shahr": "خمینی‌شهر", "Borujerd": "بروجرد",
    "Najafabad": "نجف‌آباد", "Bukan": "بوکان", "Chabahar": "چابهار", "Kish": "کیش", "Bam": "بم",
    "Baghdad": "بغداد", "Kuwait": "کویت", "Kuwait City": "کویت", "Riyadh": "ریاض", "Doha": "دوحه", "Manama": "منامه",
    "Abu Dhabi": "ابوظبی", "Dubai": "دبی", "Muscat": "مسقط", "Kabul": "کابل", "Ashgabat": "عشق‌آباد",
    "Baku": "باکو", "Yerevan": "ایروان", "Ankara": "آنکارا", "Istanbul": "استانبول", "Damascus": "دمشق",
    "Beirut": "بیروت", "Amman": "امان", "Jerusalem": "اورشلیم", "Tel Aviv-Yafo": "تل‌آویو",
    "Basra": "بصره", "Mosul": "موصل", "Erbil": "اربیل", "Karachi": "کراچی", "Islamabad": "اسلام‌آباد",
    "Herat": "هرات", "Tbilisi": "تفلیس", "Sanaa": "صنعا", "Cairo": "قاهره", "Jeddah": "جده", "Mecca": "مکه",
}


def read(name):
    with open(os.path.join(VENDOR, name), encoding="utf-8") as f:
        return f.read()


def load(name, default):
    try:
        with open(os.path.join(BASE, "data", name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def main():
    zones = load("active_zones.json", [])
    meta = load("scrape_meta.json", {})
    base = json.loads(read("basemap.json"))
    for p in base["places"]:
        p[3] = p[3] or CITY_FA.get(p[2], "")
    data = {
        "alerts": make_alerts(zones),
        "traffic": {},
        "live": bool(meta.get("live")), "hours": meta.get("lookback_hours", 24),
        "stamp": {"en": (lambda x: f"{x['greg']}, {x['irst']} IRST")(stamp()),
                  "fa": (lambda x: f"{x['jalali']}، {x['time_line_fa']}")(stamp())},
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    basemap = json.dumps(base, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = TEMPLATE.replace("__LEAFLET_CSS__", read("leaflet.css")).replace("__LEAFLET_JS__", read("leaflet.js")) \
        .replace("__BASEMAP__", basemap).replace("__DATA__", blob)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Offline map: {OUT} ({len(page) // 1024} KB, {len(data['alerts'])} reports)")


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#ecebe7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1c1d20" media="(prefers-color-scheme: dark)">
<title>Quiet Lantern · offline map</title>
<script>/* Appearance: the dashboard's saved choice (Light or Dark) when there is one, otherwise the system's */
try{var th=localStorage.getItem("utm_theme");if(th==="light"||th==="dark"){document.documentElement.dataset.theme=th;
var m=document.querySelectorAll("meta[name=theme-color]");for(var i=0;i<m.length;i++)m[i].content=th==="dark"?"#1c1d20":"#ecebe7";}}catch(e){}</script>
<style>__LEAFLET_CSS__</style>
<style>
/* Same tokens as the dashboard: warm paper grey by day, charcoal by night, following the system appearance.
   Sizes in rem so text follows the reader's size setting; controls keep a 44 pt hit region on touch screens */
:root{--bg:#ecebe7;--land:#f2f1ed;--iran:#f8f7f4;--border:#b5b4ae;--prov:#dcdbd6;--water:#cfd8de;--text:#1d1d1f;--muted:#58585d;--panel:rgba(248,247,244,.9);--edge:#dcdbd6;--fill:rgba(120,120,128,.12);--accent:#0066cc}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#1c1d20;--land:#2a2b2f;--iran:#303136;--border:#55565c;--prov:#3b3c41;--water:#1a2129;--text:#e6e6e3;--muted:#aaaaaf;--panel:rgba(42,43,47,.92);--edge:#3b3c41;--fill:rgba(120,120,128,.16);--accent:#4ea3ff}}
:root[data-theme="dark"]{color-scheme:dark;--bg:#1c1d20;--land:#2a2b2f;--iran:#303136;--border:#55565c;--prov:#3b3c41;--water:#1a2129;--text:#e6e6e3;--muted:#aaaaaf;--panel:rgba(42,43,47,.92);--edge:#3b3c41;--fill:rgba(120,120,128,.16);--accent:#4ea3ff}:root[data-theme="light"]{color-scheme:light}
html,body{margin:0;height:100%;background:var(--water);font:.9375rem/1.45 -apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Roboto,Tahoma,sans-serif;color:var(--text);-webkit-text-size-adjust:100%}
#map{position:fixed;inset:0;background:var(--water)}
.box{position:fixed;z-index:1000;background:var(--panel);-webkit-backdrop-filter:blur(18px) saturate(170%);backdrop-filter:blur(18px) saturate(170%);
  border:1px solid var(--edge);border-radius:14px;box-shadow:0 1px 3px rgba(0,0,0,.1);padding:10px 12px}
#head{top:max(10px,env(safe-area-inset-top));left:10px;right:10px;max-width:520px;display:flex;gap:10px;align-items:center;justify-content:space-between}
#head b{font-weight:600}#head small{display:block;color:var(--muted);font-size:.8125rem}#head #ind{max-width:26em;margin-top:2px}
#head button{all:unset;position:relative;cursor:pointer;display:inline-flex;align-items:center;min-height:32px;padding:0 12px;border-radius:999px;background:var(--fill);font-size:.8125rem;font-weight:600;white-space:nowrap}
#head button::before{content:"";position:absolute;inset:-6px 0}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
#legend{bottom:max(22px,env(safe-area-inset-bottom));left:10px;max-width:min(320px,calc(100% - 20px));font-size:.875rem;max-height:40vh;overflow:auto}
#legend label{display:flex;align-items:center;gap:8px;min-height:32px;cursor:pointer}
@media (pointer:coarse){#legend label{min-height:44px}}
#legend i{width:9px;height:9px;border-radius:50%;flex:none}
#legend .m{color:var(--muted);margin-top:6px;font-size:.75rem}
#banner{top:76px;left:50%;transform:translateX(-50%);font-size:.8125rem;display:none}
@media (prefers-reduced-transparency:reduce){.box,.leaflet-popup-content-wrapper,.leaflet-popup-tip{-webkit-backdrop-filter:none!important;backdrop-filter:none!important;background:var(--iran)!important}}
.leaflet-container{background:var(--water);font:inherit}
.leaflet-popup-content-wrapper,.leaflet-popup-tip{background:var(--panel);color:var(--text);-webkit-backdrop-filter:blur(18px);backdrop-filter:blur(18px)}
.leaflet-popup-content{margin:10px 12px;font-size:.875rem;line-height:1.5}
.pop b{display:block;font-weight:600}.pop .m{color:var(--muted);font-size:.8125rem;margin-top:4px}
.city{color:var(--muted);font-size:.6875rem;white-space:nowrap;text-shadow:0 0 3px var(--land),0 0 3px var(--land);pointer-events:none}
.city.cap{color:var(--text);font-weight:600}
.leaflet-control-attribution{font-size:.6875rem;background:var(--panel)!important;color:var(--muted)}
.leaflet-control-attribution a{color:inherit}
html[lang=fa] body{font-family:-apple-system,BlinkMacSystemFont,"SF Arabic",Vazirmatn,Tahoma,sans-serif}
</style>
</head>
<body>
<div id="map" role="application" aria-label="Map of reports"></div>
<div id="head" class="box"><div><b id="ttl" translate="no">Quiet Lantern</b><small id="sub"></small><small id="ind"></small></div>
  <div style="display:flex;gap:6px"><button id="lang">فارسی</button><button id="tiles"></button></div></div>
<div id="banner" class="box"></div>
<div id="legend" class="box"></div>
<noscript><p style="position:fixed;top:40%;left:0;right:0;text-align:center">This map needs JavaScript. Open the file in a browser. · برای دیدن نقشه، فایل را در مرورگر باز کنید.</p></noscript>
<script>__LEAFLET_JS__</script>
<script>
const B=__BASEMAP__, D=__DATA__;
let LANG=/^fa/.test(navigator.language||"")?"fa":"en";
const T={en:{sub:"Reports, last {h} h · "+D.stamp.en,tiles_on:"Street map",tiles_off:"Simple map",lang:"فارسی",
  none:"No reports in the last {h} hours.",nolive:"No live data in this cycle.",src:"Quiet Lantern",
  ind:"Independent: not affiliated with any country, government, party or group. Not a spy tool; collects no personal information. Only for people's safety.",
  air:"Air traffic",ship:"Ship traffic",ver:"verified",offline:"Street map needs a connection; showing the built-in map."},
 fa:{sub:"گزارش‌های {h} ساعت گذشته، "+D.stamp.fa,tiles_on:"نقشه خیابان‌ها",tiles_off:"نقشه ساده",lang:"English",
  none:"در {h} ساعت گذشته گزارشی ثبت نشده است.",nolive:"در این دوره داده زنده‌ای دریافت نشد.",src:"سوسو",
  ind:"مستقل است و به هیچ کشور، دولت، حزب یا گروهی وابسته نیست. ابزار جاسوسی نیست و هیچ اطلاعات شخصی جمع نمی‌کند. فقط برای ایمنی مردم.",
  air:"ترافیک هوایی",ship:"ترافیک دریایی",ver:"تأییدشده",offline:"نقشه خیابان‌ها به اینترنت نیاز دارد؛ نقشه داخلی نمایش داده می‌شود."}};
const t=(k)=>T[LANG][k].replace("{h}",LANG==="fa"?(+D.hours).toLocaleString("fa-IR"):D.hours);
/* Report types arrive in title case ("Field Report"); like the dashboard, English uses sentence case */
const sc=x=>String(x||"").split(" ").map((w,i)=>i&&!/^[A-Z]{2,}$/.test(w)?w.toLowerCase():w).join(" ");
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const cs=getComputedStyle(document.documentElement),v=n=>cs.getPropertyValue(n).trim();
const RM=matchMedia("(prefers-reduced-motion: reduce)").matches;
const map=L.map("map",{preferCanvas:true,zoomSnap:1,minZoom:4,maxZoom:12,worldCopyJump:false,attributionControl:true,zoomAnimation:!RM,fadeAnimation:!RM,markerZoomAnimation:!RM}).setView([32.4,53.7],5);
map.attributionControl.setPrefix("Leaflet").addAttribution("Natural Earth · geoBoundaries");
const ren=L.canvas({padding:.5});
map.createPane("base");map.getPane("base").style.zIndex=200;
const baseL=L.layerGroup().addTo(map);
L.geoJSON({type:"FeatureCollection",features:B.lakes},{pane:"base",renderer:ren,interactive:false,style:{stroke:false,fillColor:v("--water"),fillOpacity:1}});
L.geoJSON({type:"FeatureCollection",features:B.countries},{pane:"base",renderer:ren,interactive:false,
  style:f=>({color:v("--border"),weight:f.properties.iso==="IRN"?1.4:.8,fillColor:f.properties.iso==="IRN"?v("--iran"):v("--land"),fillOpacity:1})}).addTo(baseL);
L.geoJSON({type:"FeatureCollection",features:B.provinces},{pane:"base",renderer:ren,interactive:false,style:{color:v("--prov"),weight:.7,fill:false}}).addTo(baseL);
L.geoJSON({type:"FeatureCollection",features:B.lakes},{pane:"base",renderer:ren,interactive:false,style:{stroke:false,fillColor:v("--water"),fillOpacity:1}}).addTo(baseL);
const cities=L.layerGroup().addTo(map);
function drawCities(){cities.clearLayers();const z=map.getZoom();
  B.places.forEach(([la,lo,en,fa,cap,pop])=>{if(!(cap||pop>=(z>=7?250000:z>=6?600000:1500000)))return;
    cities.addLayer(L.circleMarker([la,lo],{radius:cap?3:2,weight:0,fillColor:v("--muted"),fillOpacity:.9,interactive:false,renderer:ren}));
    cities.addLayer(L.marker([la,lo],{interactive:false,icon:L.divIcon({className:"city"+(cap?" cap":""),html:esc(LANG==="fa"&&fa?fa:en),iconSize:null,iconAnchor:[-5,7]})}));});}
map.on("zoomend",drawCities);
/* Optional street tiles (CARTO allows use without a referring site); the built-in map stays underneath */
const TH=document.documentElement.dataset.theme,dark=TH?TH==="dark":matchMedia("(prefers-color-scheme:dark)").matches;
const tiles=L.tileLayer(`https://{s}.basemaps.cartocdn.com/${dark?"dark_all":"light_all"}/{z}/{x}/{y}{r}.png`,{subdomains:"abcd",maxZoom:18,
  attribution:'© OpenStreetMap contributors © CARTO'});
let tilesOn=false,tileErr=0;tiles.on("tileerror",()=>{if(++tileErr===3){toggleTiles(false);note(t("offline"));}});
function toggleTiles(on){tilesOn=on;on?tiles.addTo(map):map.removeLayer(tiles);cities[on?"remove":"addTo"](map);if(!on)drawCities();$("tiles").textContent=on?t("tiles_off"):t("tiles_on");}
function note(s){const b=$("banner");b.textContent=s;b.style.display="block";}
function $(i){return document.getElementById(i)}
/* Reports */
const groups={},layers=L.layerGroup().addTo(map);
const fmt=iso=>iso?new Intl.DateTimeFormat(LANG==="fa"?"fa-IR-u-ca-persian":"en-GB",{timeZone:"Asia/Tehran",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit",hour12:false}).format(new Date(iso)):"";
D.alerts.forEach(a=>{if(a.lat==null)return;const g=groups[a.type]||(groups[a.type]={a,n:0,l:L.layerGroup().addTo(layers),on:true});g.n++;
  if(a.r)g.l.addLayer(L.circle([a.lat,a.lon],{radius:a.r,color:a.color,weight:1,fillOpacity:.12,interactive:false,renderer:ren}));
  g.l.addLayer(L.circleMarker([a.lat,a.lon],{radius:a.danger?7:5.5,color:"#fff",weight:1,fillColor:a.color,fillOpacity:.92,renderer:ren})
    .bindPopup(()=>`<div class="pop" dir="${LANG==="fa"?"rtl":"ltr"}"><b>${esc(LANG==="fa"&&a.type_fa?a.type_fa:sc(a.type))}</b>${esc(a.place)}<div>${esc(LANG==="fa"&&a.fa?a.fa:a.en)}</div><div class="m">${fmt(a.t)}${a.verified?" · "+t("ver"):""}</div></div>`,{maxWidth:280}));});
const tgroups={};[["aircraft","air","#1e88e5"],["ships","ship","#00897b"]].forEach(([k,lab,c])=>{const it=(D.traffic||{})[k]||[];if(!it.length)return;
  const l=L.layerGroup();it.forEach(([la,lo,tip])=>l.addLayer(L.circleMarker([la,lo],{radius:3,weight:0,fillColor:c,fillOpacity:.8,renderer:ren}).bindTooltip(tip)));
  tgroups[k]={l,lab,c,n:it.length,on:false};});
function legend(){
  $("legend").innerHTML=Object.entries(groups).sort((a,b)=>b[1].n-a[1].n).map(([k,g])=>`<label><input type="checkbox" data-g="${esc(k)}" ${g.on?"checked":""}><i style="background:${esc(g.a.color)}"></i>${esc(LANG==="fa"&&g.a.type_fa?g.a.type_fa:sc(k))} (${LANG==="fa"?g.n.toLocaleString("fa-IR"):g.n})</label>`).join("")+
    Object.entries(tgroups).map(([k,g])=>`<label><input type="checkbox" data-tg="${k}" ${g.on?"checked":""}><i style="background:${g.c}"></i>${t(g.lab)} (${LANG==="fa"?g.n.toLocaleString("fa-IR"):g.n})</label>`).join("")+
    `<div class="m">${t("src")}</div>`;
}
$("legend").onchange=e=>{const x=e.target;if(x.dataset.g){const g=groups[x.dataset.g];g.on=x.checked;g.on?layers.addLayer(g.l):layers.removeLayer(g.l);}
  if(x.dataset.tg){const g=tgroups[x.dataset.tg];g.on=x.checked;g.on?g.l.addTo(map):map.removeLayer(g.l);}};
function render(){document.documentElement.lang=LANG;document.documentElement.dir="ltr";["head","legend","banner"].forEach(i=>$(i).dir=LANG==="fa"?"rtl":"ltr");$("ttl").textContent=t("src");$("sub").textContent=t("sub");$("ind").textContent=t("ind");$("lang").textContent=t("lang");
  $("tiles").textContent=tilesOn?t("tiles_off"):t("tiles_on");legend();drawCities();
  if(!D.live)note(t("nolive"));else if(!D.alerts.length)note(t("none"));}
$("lang").onclick=()=>{LANG=LANG==="fa"?"en":"fa";map.closePopup();render();};
$("tiles").onclick=()=>toggleTiles(!tilesOn);
const pts=D.alerts.filter(a=>a.lat!=null).map(a=>[a.lat,a.lon]);
if(pts.length>1)map.fitBounds(pts,{padding:[40,40],maxZoom:7});
render();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
