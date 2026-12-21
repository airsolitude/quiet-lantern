"""AI-assisted key developments (optional), via OpenRouter.

Reads the cycle's collected items (wire headlines, official statements, party media,
OSINT posts) and asks a language model for 3-6 key developments relevant to the
risk of renewed hostilities, in English and Persian.

Safeguards:
  - The model only sees numbered source items and must cite them as [n].
    Any point without a valid citation is discarded.
  - The prompt requires attribution of claims ("Fars claims ...")
    and forbids predictions, probabilities, added facts and emoji.
  - Output is labelled "AI-assisted" wherever it appears, with links to the cited items.
  - Free models first; a low-cost paid model last. If every model fails (no key,
    rate limit, no credits), the brief falls back to the rule-based key points.

Env:
  OPENROUTER_API_KEY   required to enable the digest
  AI_DIGEST            "false" disables the call (used for the :47 page refreshes)
  OPENROUTER_MODELS    comma-separated override of the model chain
"""
import json
import os
import re
import time

import requests

from feed import FORCES

DEFAULT_MODELS = [
    "z-ai/glm-5.3:free",              # free
    "google/gemma-4-31b-it:free",     # free, strong multilingual
    "nvidia/nemotron-3-ultra-550b-a55b:free",  # free
    "deepseek/deepseek-v4.1-flash",   # paid fallback: ~$0.05 / $0.48 per 1M tokens
]
API = "https://openrouter.ai/api/v1/chat/completions"
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\uFE0F\u200D]+")

SYSTEM = """You are an OSINT analyst writing for a civilian-safety situation brief on Iran.
You receive numbered source items collected in the last 24-72 hours. Each item has its
source, the source type (wire, official, party media, osint) and its text.

Task: identify the 3 to 6 developments most relevant to the risk of renewed or expanded
hostilities involving Iran (strikes, official statements of intent, diplomacy,
nuclear issues, sanctions and shipping). Merge items that report the same development.

Rules:
- Use only information in the items. Do not add facts, context, numbers or names.
- Cite every point with item numbers in square brackets, for example [3] or [2][7].
- Attribute claims. Party media and official statements are claims of that party:
  write "Fars reports ...", "the White House said ...". OSINT posts
  are unverified: write "OSINT accounts report ...". Wire reports may be stated plainly.
- Skip entirely any item about a country's own fighting services or police, their sites, units,
  personnel or movements, or about domestic unrest or detentions. Do not name such services at all.
- No predictions, no probabilities, no recommendations, no adjectives of alarm, no emoji.
- Neutral, technical register. One sentence per point, at most 35 words.
- Provide a faithful Persian translation of each point in formal news Persian (BBC Persian style).
  Standard renderings: Reuters = رویترز, AP = آسوشیتدپرس, naval blockade = محاصره دریایی,
  regardless of = صرف‌نظر از.

Return only JSON:
{"points": [{"en": "...", "fa": "...", "cites": [1, 4], "topic": "conflict|diplomacy|nuclear|economic|other"}]}"""

TOPICS = {"conflict", "diplomacy", "nuclear", "economic", "other"}
KIND_NAME = {"official": "official", "state_media": "party media", "osint": "osint", "wire": "wire"}


def build_items(news, statements, max_items=45):
    """Numbered item list for the prompt: statements first (they carry the voices), then wires."""
    items = []
    for s in statements:
        items.append({"source": f"{s['source']} ({s['affil']})", "kind": s["kind"],
                      "text": s["point"], "link": s["link"], "t": s["published_utc"]})
    for n in news:
        items.append({"source": n["source"], "kind": "wire", "text": n["title"],
                      "link": n["link"], "t": n["published_utc"]})
    return items[:max_items]


def _prompt(items):
    lines = [f"[{i}] {it['t']} | {it['source']} | {KIND_NAME.get(it['kind'], it['kind'])} | {it['text']}"
             for i, it in enumerate(items, 1)]
    return "Items:\n" + "\n".join(lines)


def _parse(content):
    content = content.strip()
    m = re.search(r"\{.*\}", content, re.S)
    if not m:
        raise ValueError("no JSON")
    return json.loads(m.group(0))


def _dedupe(srcs):
    seen, out = set(), []
    for x in srcs:
        if x["source"] not in seen:
            seen.add(x["source"])
            out.append(x)
    return out


def _validate(data, items):
    out = []
    for p in (data.get("points") or [])[:6]:
        cites = sorted({int(c) for c in (p.get("cites") or []) if str(c).isdigit() and 1 <= int(c) <= len(items)})
        en = EMOJI_RE.sub("", str(p.get("en") or "")).strip()
        fa = EMOJI_RE.sub("", str(p.get("fa") or "")).strip()
        en = re.sub(r"\s*(\[\d+\])+\s*", " ", en).strip()  # citations are rendered from `cites`
        fa = re.sub(r"\s*(\[\d+\])+\s*", " ", fa).strip()
        en = re.sub(r"\s+([.,;:])", r"\1", en)
        fa = re.sub(r"\s+([.,;:،؛])", r"\1", fa)
        if not cites or len(en) < 15:
            continue  # uncited points are dropped
        if FORCES.search(en) or FORCES.search(fa):
            continue
        topic = str(p.get("topic") or "other").lower()
        topic = topic if topic in TOPICS else "other"
        out.append({"en": en, "fa": fa, "topic": topic,
                    "sources": _dedupe([{"n": c, "source": items[c - 1]["source"], "kind": items[c - 1]["kind"],
                                 "link": items[c - 1]["link"]} for c in cites])})
    return out


def digest(news, statements):
    """Returns {"points": [...], "model": id} or {"error": reason}. Never raises."""
    key = os.getenv("OPENROUTER_API_KEY")
    if not key:
        return {"error": "no OPENROUTER_API_KEY"}
    if os.getenv("AI_DIGEST", "true").lower() == "false":
        return {"error": "disabled for this run"}
    items = build_items(news, statements)
    if len(items) < 3:
        return {"error": "too few items"}
    models = [m.strip() for m in os.getenv("OPENROUTER_MODELS", "").split(",") if m.strip()] or DEFAULT_MODELS
    errors = []
    for model in models:
        for attempt in range(2):
            try:
                r = requests.post(API, timeout=120, headers={
                    "Authorization": f"Bearer {key}",
                    "HTTP-Referer": "https://airsolitude.github.io/quiet-lantern/",
                    "X-Title": "Quiet Lantern",
                }, json={
                    "model": model,
                    "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": _prompt(items)}],
                    "temperature": 0.1,
                    "max_tokens": 4000,
                    "response_format": {"type": "json_object"},
                    "reasoning": {"effort": "low", "exclude": True},
                })
                if r.status_code == 429 and attempt == 0:
                    time.sleep(8)
                    continue
                if r.status_code != 200:
                    msg = (r.json().get("error") or {}).get("message", "") if r.headers.get("content-type", "").startswith("application/json") else ""
                    errors.append(f"{model}: HTTP {r.status_code} {msg[:120]}")
                    break
                body = r.json()
                ch = (body.get("choices") or [{}])[0]
                content = (ch.get("message") or {}).get("content") or ""
                if not content.strip():
                    errors.append(f"{model}: empty content (finish={ch.get('finish_reason')})")
                    break
                points = _validate(_parse(content), items)
                if len(points) >= 2:
                    return {"points": points, "model": model}
                errors.append(f"{model}: {len(points)} valid points")
                break
            except Exception as e:
                errors.append(f"{model}: {type(e).__name__} {str(e)[:80]}")
                break
    return {"error": "; ".join(errors)}
