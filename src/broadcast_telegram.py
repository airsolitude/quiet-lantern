"""Hourly map update: posts the PNG snapshot and the offline HTML map to Telegram."""
import json
import os
import sys

import requests

from fmt import fa_num
from report_text import LEVEL_FA, e, footer, header, odds_inline, odds_inline_fa


def _load(base_dir, name, default):
    try:
        with open(os.path.join(base_dir, "data", name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def map_caption(base_dir):
    """Photo caption, kept under Telegram's 1024-character limit."""
    meta = _load(base_dir, "scrape_meta.json", {})
    zones = _load(base_dir, "active_zones.json", [])
    brief = _load(base_dir, "brief.json", {})
    fa_names = {z.get("zone_name"): z.get("zone_name_fa") for z in zones if z.get("zone_name_fa")}
    by_layer = sorted((meta.get("by_layer") or {}).items(), key=lambda x: -x[1])
    total = meta.get("count", len(zones))
    hrs = meta.get("lookback_hours", 24)

    lines = header("Quiet Lantern | Hourly map update") + [""]
    lines.append(f"<b>Reports ({hrs}h):</b> {total}" + (
        " | " + ", ".join(f"{e(k)} {v}" for k, v in by_layer[:5]) if by_layer else ""))
    ind, level = brief.get("indicators"), brief.get("level")
    if ind and level:
        lines.append(f"<b>Ground activity:</b> {level} (kinetic reports {ind['kinetic24']}, " +
                     (f"{ind['ratio']:.1f}x 6-day mean)" if ind.get("ratio") else "baseline still building)"))
    odds = brief.get("odds") or {}
    if odds_inline(odds):
        lines.append(f"<b>Renewed hostilities, market-implied:</b> {e(odds_inline(odds))}")
    lines.append("")
    fa = [f"گزارش‌ها ({fa_num(hrs)} ساعت): {fa_num(total)}"]
    if by_layer:
        fa[0] += " | " + "، ".join(f"{fa_names.get(k, k)} {fa_num(v)}" for k, v in by_layer[:3])
    if level:
        fa.append(f"فعالیت میدانی: {LEVEL_FA.get(level, level)}")
    if odds_inline_fa(odds):
        fa.append(f"احتمال ازسرگیری درگیری (بازار): {odds_inline_fa(odds)}")
    lines += [e(x) for x in fa] + [""]
    lines.append("<i>Field and citizen reports are largely unverified. Probabilities are market-implied, not forecasts.</i>")
    lines += footer()
    cap = "\n".join(lines)
    while len(cap) > 1024 and len(lines) > 6:
        lines.pop(-(len(footer()) + 2))  # trim detail lines above the disclaimer and footer
        cap = "\n".join(lines)
    return cap

def tg_reason(e):
    """Safe failure reason: HTTP status + Telegram's description. Never includes the URL/token."""
    resp = getattr(e, "response", None)
    if resp is None:
        return type(e).__name__
    try:
        desc = resp.json().get("description", "")
    except Exception:
        desc = ""
    return f"HTTP {resp.status_code} {desc}".strip()


def broadcast_to_telegram():
    BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

    if not BOT_TOKEN or not CHAT_ID:
        print("Error: Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID environment variables.")
        sys.exit(1)

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    image_path = os.path.join(base_dir, "alert_map.png")
    html_path = os.path.join(base_dir, "mesh_map_offline.html")

    base_url = f"https://api.telegram.org/bot{BOT_TOKEN}"
    failures = 0

    # 1. Send the Snapshot Image
    print("Uploading visual snapshot to Telegram...")
    bilingual_image_caption = map_caption(base_dir)

    try:
        with open(image_path, 'rb') as photo:
            response = requests.post(
                f"{base_url}/sendPhoto",
                data={
                    "chat_id": CHAT_ID,
                    "caption": bilingual_image_caption,
                    "parse_mode": "HTML",
                },
                files={"photo": photo},
                timeout=30
            )
            response.raise_for_status()
            print("Snapshot uploaded successfully.")
    except Exception as e:
        failures += 1
        # Don't print e: request exceptions include the URL, which contains the bot token
        print(f"Failed to send photo: {tg_reason(e)}")

    # 2. Send the Offline HTML File
    print("Uploading offline HTML mesh...")
    
    bilingual_doc_caption = "\n".join([
        "<b>Offline interactive map (HTML)</b>",
        "Works offline: the base map, borders, cities and reports are built into the file. A street map layer can be switched on when connected.",
        "",
        "نقشه تعاملی آفلاین (HTML). بدون اینترنت کار می‌کند: نقشه پایه، مرزها، شهرها و گزارش‌ها درون فایل هستند. در صورت اتصال، لایه نقشه خیابان‌ها قابل فعال‌سازی است.",
        "",
    ] + footer())

    try:
        with open(html_path, 'rb') as document:
            response = requests.post(
                f"{base_url}/sendDocument",
                data={
                    "chat_id": CHAT_ID,
                    "caption": bilingual_doc_caption,
                    "parse_mode": "HTML",
                },
                files={"document": document},
                timeout=30
            )
            response.raise_for_status()
            print("HTML Document uploaded successfully.")
    except Exception as e:
        failures += 1
        print(f"Failed to send document: {tg_reason(e)}")

    # Make the workflow step go red instead of silently "succeeding"
    if failures:
        sys.exit(1)

if __name__ == "__main__":
    broadcast_to_telegram()
