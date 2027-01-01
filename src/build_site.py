"""Build the GitHub Pages dashboard in ./public.

public/index.html  - dashboard (English / Persian, light / dark), rendered client-side from site/template.html,
                     with the stylesheet and scripts in site/app/ inlined where the template names them
public/vendor/     - self-hosted Leaflet (map), uPlot (chart) and the Persian font, all loaded on demand
public/map.html    - the self-contained offline map (mesh_map_offline.html), download only
public/safe/       - Stay safe guide (guide.json) and safe places per province from OpenStreetMap, loaded on demand
public/sw.js       - keeps a copy of the page and its latest data in the browser, so it opens without internet
public/data/*.json - the raw data behind the page (flights.json loads with the Map tab only)
"""
import json
import os
import re
import shutil
from datetime import datetime, timezone

import flights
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


# Reports often carry their own time line ("13:22 local time | 09:52 Universal Time (UTC)"); the page shows the time already
_D = r"[0-9\u06f0-\u06f9]{1,2}:[0-9\u06f0-\u06f9]{2}"
STAMP = re.compile(_D + r"\s*(?:local time|\u0628\u0647 \u0648\u0642\u062a \u0645\u062d\u0644\u06cc)\s*[|\u060c,]?\s*(?:" + _D +
                   r"\s*(?:(?:Coordinated\s+)?Universal Time|UTC|\u0628\u0647 \u0648\u0642\u062a \u062c\u0647\u0627\u0646\u06cc)\s*(?:\(UTC\))?)?", re.I)


FA_TEXT = re.compile(r"[\u0600-\u06ff]")


def first_line(s):
    """First line of the report text that says something, without its time stamp."""
    for line in (s or "").split("\n"):
        line = re.sub(r"\s{2,}", " ", STAMP.sub("", line)).strip(" |\u060c,.-")
        if line:
            return line
    return ""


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
        "place_fa": "\u060c ".join(x for x in (z.get("city_fa"), z.get("province_fa")) if x and FA_TEXT.search(x)),
        "en": first_line(z.get("description_en")), "fa": first_line(z.get("description_fa")),
        "t": iso(z.get("created_at")), "verified": z.get("verified") == "verified",
    } for i, z in enumerate(sorted(zones, key=lambda z: iso(z.get("created_at")), reverse=True)[:500])]


TG_KIND = {"explosion": ("Explosion reported in {c}", "\u06af\u0632\u0627\u0631\u0634 \u0627\u0646\u0641\u062c\u0627\u0631 \u062f\u0631 {c}"),
           "evacuation": ("Evacuation reported in {c}", "\u06af\u0632\u0627\u0631\u0634 \u062a\u062e\u0644\u06cc\u0647 \u062f\u0631 {c}"),
           "airspace": ("Airspace notice reported for {c}", "\u06af\u0632\u0627\u0631\u0634 \u062d\u0631\u06cc\u0645 \u0647\u0648\u0627\u06cc\u06cc \u062f\u0631 {c}"),
           "earthquake": ("Earthquake reported in {c}", "\u06af\u0632\u0627\u0631\u0634 \u0632\u0645\u06cc\u0646\u200c\u0644\u0631\u0632\u0647 \u062f\u0631 {c}")}


def tg_zones(tg, attack):
    """Reader reports from the Telegram news source as map/feed entries: our own one-line summary per city burst
    (never the source's text), placed at the city centre, unverified unless another source agrees."""
    corr = {c["en"] for c in (attack or {}).get("cities") or [] if c.get("corroborated")}
    out = []
    for c in (tg or {}).get("clusters") or []:
        en, fa = TG_KIND.get(c.get("cat"), TG_KIND["explosion"])
        n = c.get("n", 1)
        out.append({
            "zone_name": "Reader reports", "zone_name_fa": "\u06af\u0632\u0627\u0631\u0634 \u0645\u0631\u062f\u0645\u06cc",
            "layer": "readerReport", "lat": c["lat"], "lon": c["lon"], "city": c["city"], "province": c.get("province"),
            "city_fa": c.get("city_fa"), "province_fa": None,
            "description_en": en.format(c=c["city"]) + (f" ({n} messages)" if n > 1 else "") + ". Unverified reader reports.",
            "description_fa": fa.format(c=c.get("city_fa") or c["city"]) + (f" ({n} \u067e\u06cc\u0627\u0645)".translate(str.maketrans("0123456789", "\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9")) if n > 1 else "") + "\u060c \u06af\u0632\u0627\u0631\u0634 \u0645\u0631\u062f\u0645\u06cc \u062a\u0623\u06cc\u06cc\u062f\u0646\u0634\u062f\u0647.",
            "verified": "verified" if c["city"] in corr and c.get("cat") == "explosion" else "not-verified",
            "created_at": c.get("last"), "color": "#c77700", "danger_radius_m": None, "is_danger": False,
        })
    return out


def _pt(series, i):
    try:
        v = series[i]
        return None if v is None else float(v)
    except (IndexError, TypeError, ValueError):
        return None


def make_signals(brief, hist, fl=None):
    """Early-warning signals: each source compared with its own recent normal, with fixed, published thresholds.
    States: ok, watch, alert. Trend: up, flat, down. No combined probability is produced."""
    out = []
    ser = (hist or {}).get("series") or {}
    for pair, key in (("US–Iran", "odds_us"), ("Israel–Iran", "odds_il")):
        s = (ser.get(pair) or {}).get("week") or []
        now, d1, d7 = _pt(s, -1), _pt(s, -2), _pt(s, -8)
        if now is None:
            continue
        ch7 = None if d7 is None else now - d7
        ch1 = None if d1 is None else now - d1
        state = "alert" if now >= 50 or (ch7 or 0) >= 15 else "watch" if now >= 25 or (ch7 or 0) >= 7 else "ok"
        trend = "flat" if ch1 is None or abs(ch1) < 3 else ("up" if ch1 > 0 else "down")
        out.append({"id": key, "pair": pair, "value": round(now), "ch1": None if ch1 is None else round(ch1),
                    "ch7": None if ch7 is None else round(ch7), "state": state, "trend": trend})
    ind = (brief or {}).get("indicators") or {}
    if ind:
        k24, base, ratio = ind.get("kinetic24", 0), ind.get("kinetic_base"), ind.get("ratio")
        if ratio:
            state = "alert" if ratio >= 3 and k24 >= 10 else "watch" if ratio >= 1.5 and k24 >= 5 else "ok"
            trend = "up" if ratio >= 1.5 else "down" if ratio <= 0.67 else "flat"
        else:  # baseline still building: no ratio, and never above watch on the count alone
            state, trend = ("watch" if k24 >= 10 else "ok"), "flat"
        out.append({"id": "kinetic", "value": k24, "base": base, "ratio": ratio, "state": state, "trend": trend,
                    "building": not ratio, "base_days": ind.get("base_days")})
        ev = ind.get("evac24", 0)
        out.append({"id": "evac", "value": ev, "state": "alert" if ev else "ok", "trend": "up" if ev else "flat"})
        nt = ind.get("notam24", 0)
        air = {"id": "airspace", "value": nt, "state": "alert" if nt >= 3 else "watch" if nt else "ok",
               "trend": "up" if nt else "flat"}
        # Supporting information only: a big drop in civilian flights over Iran lifts airspace to Elevated
        if fl and fl.get("drop") and not fl.get("delayed") and air["state"] == "ok":
            air.update(state="watch", flights_drop=True)
        out.append(air)
        esc, de = ind.get("esc", 0), ind.get("deesc", 0)
        calm = de >= 5 and de > esc / 2
        out.append({"id": "tone", "value": esc, "deesc": de, "of": ind.get("headlines", 0),
                    "state": "alert" if esc >= 15 and not calm else "watch" if esc >= 5 and not calm else "ok",
                    "trend": "up" if esc > de else "down" if de > esc else "flat"})
    if fl:
        # Shown as a row, not counted as a signal of its own (it feeds the airspace signal)
        r = fl.get("ratio")
        out.append({"id": "flights", "info": True, "value": fl["value"], "base": fl.get("base"), "ratio": r,
                    "building": not fl.get("ready"), "base_days": fl.get("base_days"), "t": fl.get("t"),
                    "delayed": fl.get("delayed"), "state": "watch" if fl.get("drop") and not fl.get("delayed") else "ok",
                    "trend": "flat" if not r else "down" if r <= 0.67 else "up" if r >= 1.5 else "flat"})
    return out


def make_forecast(fc):
    """Compact forecast for the status card (first paint) and the backtest for About (How accurate is this)."""
    if not fc or not fc.get("horizons"):
        return None, None
    card = {"t": fc.get("generated"), "state": fc.get("state"), "missing": fc.get("missing") or [],
            "h": {k: {x: v.get(x) for x in ("p", "low", "high")} for k, v in fc["horizons"].items()},
            "dr": [{"id": d["id"], "dir": d["dir"]} for d in fc.get("top_drivers") or []]}
    acc = {"backtest": fc.get("backtest"), "leads": fc.get("event_leads_7d"), "cal": fc.get("calibration_7d"),
           "events": fc.get("events"), "trained": fc.get("model_trained"),
           "verified": fc.get("events_verified_through"), "checked": (fc.get("events_auto") or {}).get("checked_through"),
           "methods": {k: v.get("method") for k, v in fc["horizons"].items()}}
    return card, acc


INCLUDE = re.compile(r"^/\*@include (app/[\w.-]+)\*/\n", re.M)


def expand(page):
    """Inline site/app/* where the template has a line /*@include app/<file>*/ (one file per line, kept verbatim),
    so the page stays a single file with no extra requests while its parts are edited separately."""
    def one(m):
        with open(os.path.join(SITE, m.group(1)), encoding="utf-8") as f:
            return f.read()
    return INCLUDE.sub(one, page)


def minify(page):
    """Light, safe minification: drop CSS comments and indentation, and JS block comments on their own lines.
    String contents are untouched (no line is joined), so behaviour cannot change."""
    def css(m):
        body = re.sub(r"/\*.*?\*/", "", m.group(1), flags=re.S)
        body = "\n".join(l.strip() for l in body.splitlines() if l.strip())
        # no space is needed around { } ; , > (the stylesheet has no strings other than content:"")
        body = re.sub(r"\s*([{};,>])\s*", r"\1", body).replace(";}", "}")
        return "<style>" + body + "</style>"
    page = re.sub(r"<style>(.*?)</style>", css, page, flags=re.S)

    def js(m):
        out, skip = [], False
        for l in m.group(2).splitlines():
            st = l.strip()
            if not skip and st.startswith("/*"):
                skip = "*/" not in st
                continue
            if skip:
                skip = "*/" not in st
                continue
            if st:
                out.append(st)
        return m.group(1) + "\n".join(out) + "</script>"
    page = re.sub(r"(<script>)(.*?)</script>", js, page, flags=re.S)
    # markup indentation (outside scripts and the stylesheet): a newline already separates the words, so no space is lost
    parts = re.split(r"(<script.*?</script>|<style>.*?</style>)", page, flags=re.S)
    return "".join(x if i % 2 else re.sub(r"\n[ \t]+", "\n", x) for i, x in enumerate(parts))


def main():
    os.makedirs(os.path.join(PUB, "data"), exist_ok=True)
    zones = load("active_zones.json", [])
    meta = load("scrape_meta.json", {})
    brief = load("brief.json", {})
    attack = load("attack_state.json", {})
    zones = zones + tg_zones(load("tg_reports.json", {}), attack)

    for name in ("active_zones.json", "scrape_meta.json", "brief.json", "odds_history.json", "report_history.json",
                 "flights.json", "flight_history.json", "forecast.json", "forecast_model.json", "forecast_features.json", "events_auto.json", "attack_state.json"):
        src = os.path.join(DATA, name)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(PUB, "data", name))
    map_src = os.path.join(BASE, "mesh_map_offline.html")
    has_map = os.path.exists(map_src)
    if has_map:
        shutil.copy(map_src, os.path.join(PUB, "map.html"))
    if os.path.exists(os.path.join(BASE, "alert_map.png")):
        shutil.copy(os.path.join(BASE, "alert_map.png"), os.path.join(PUB, "alert_map.png"))

    n_tg = sum(1 for z in zones if z.get("layer") == "readerReport")
    if n_tg:
        meta = dict(meta, count=meta.get("count", 0) + n_tg, by_layer=dict(meta.get("by_layer") or {}, **{"Reader reports": n_tg}))
    fa_names = {z.get("zone_name"): z.get("zone_name_fa") for z in zones if z.get("zone_name_fa")}
    def num(v):
        try:
            return round(float(v), 5)
        except (TypeError, ValueError):
            return None

    alerts = make_alerts(zones)
    fl_now = load("flights.json", None)
    signals = make_signals(brief, load("odds_history.json", {}), flights.summary(load("flight_history.json", None), fl_now))

    fc_card, fc_acc = make_forecast(load("forecast.json", None))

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
        # Attacks reported now (attack_state.py) is observed, and replaces the statistical level while it lasts
        "level": "Attacks" if attack.get("active") else brief.get("level"),
        "atk": {"last": attack.get("last"), "since": attack.get("since"), "src": attack.get("sources"),
                "c": [{"en": c["en"], "fa": c["fa"], "t": c["last"], "v": c["corroborated"]} for c in attack.get("cities") or []][:12]}
               if attack.get("active") else None,
        "ind": brief.get("indicators"),
        "odds": [dict(r, deadline_iso=deadline_iso(r.get("deadline"))) for r in (brief.get("odds") or {}).get("rows", [])],
        "odds_error": (brief.get("odds") or {}).get("error"),
        "alerts": alerts,
        "signals": signals,
        "news": headlines,
        "statements": statements,
        "ai": (brief.get("ai") or {}).get("points") or [],
        "ai_model": (brief.get("ai") or {}).get("model"),
        "has_map": has_map,
        "has_flights": bool(fl_now and fl_now.get("fetched_utc")),
        "forecast": fc_acc,
        "telegram": TELEGRAM,
        "channel": CHANNEL,
    }
    # Small first-paint payload: the status card and the latest reports render from it before the rest arrives
    status = {k: payload[k] for k in ("generated", "live", "level", "atk", "ind", "signals")}
    status.update(top=alerts[:5], count_alerts=len(alerts), fc=fc_card)
    enc = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    with open(os.path.join(SITE, "template.html"), encoding="utf-8") as f:
        page = minify(expand(f.read())).replace("__STATUS__", enc(status)).replace("__DATA__", enc(payload))
    shutil.copytree(os.path.join(SITE, "vendor"), os.path.join(PUB, "vendor"), dirs_exist_ok=True)
    # Stay safe: the guide and the safe-places files (OpenStreetMap), loaded after the page or on demand
    shutil.copytree(os.path.join(SITE, "safe"), os.path.join(PUB, "safe"), dirs_exist_ok=True)
    shutil.copy(os.path.join(SITE, "sw.js"), os.path.join(PUB, "sw.js"))
    with open(os.path.join(PUB, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    # Small file the open page polls to learn that newer data is published
    with open(os.path.join(PUB, "data", "version.json"), "w", encoding="utf-8") as f:
        json.dump({"generated": payload["generated"]}, f)
    print(f"Built public/index.html ({len(zones)} alerts, level {brief.get('level')}, {len(headlines)} headlines)")


if __name__ == "__main__":
    main()
