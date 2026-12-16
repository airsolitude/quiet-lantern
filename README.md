<div align="center">

<img src=".github/social-preview.png" alt="Quiet Lantern · سوسو" width="100%">

# Quiet Lantern · سوسو

**Calm, sourced updates on Iran, built for civilian safety.**
**اخبار آرام و مستند درباره ایران، برای امنیت مردم.**

[![Dashboard](https://img.shields.io/badge/Dashboard-open-2ea44f)](https://airsolitude.github.io/quiet-lantern/)
[![Telegram](https://img.shields.io/badge/Telegram-join-26A5E4?logo=telegram&logoColor=white)](https://t.me/urbantransitmesh)
[![Map update](https://github.com/airsolitude/quiet-lantern/actions/workflows/broadcast.yml/badge.svg)](https://github.com/airsolitude/quiet-lantern/actions/workflows/broadcast.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![English | فارسی](https://img.shields.io/badge/lang-English%20%7C%20%D9%81%D8%A7%D8%B1%D8%B3%DB%8C-orange)

[English](#what-is-quiet-lantern) · [فارسی](#سوسو-چیست)

</div>

---

## What is Quiet Lantern?

A lantern you keep low in the dark: enough light to see the road, without drawing attention. That is the idea. When news about Iran is loud, scary and full of rumours, Quiet Lantern gives you a short, steady picture of what is actually being reported, so you and your family can make calmer decisions.

**What it does**

- 🗺️ **Live map** of reports across Iran: strikes, evacuation notices, checkpoints, airspace warnings and more, refreshed twice an hour.
- 📊 **Risk at a glance**: a simple Low / Elevated / High / Severe level for ground activity, plus what prediction markets say about the chance of renewed fighting in the next 7 and 30 days.
- ☀️ **One morning brief** on Telegram at 08:00 Tehran time, in English and Persian.
- 🚨 **Alerts only when it matters**: a new evacuation notice, a sudden jump in attacks, or a sharp change in the odds. No noise in between.
- 📴 **Works offline**: every post includes a map file that opens with no internet, even inside Telegram.
- 🔒 **No tracking**: no cookies, no analytics, no accounts.

**How to use it**

1. Open the [dashboard](https://airsolitude.github.io/quiet-lantern/) (switch between English and فارسی at the top).
2. Join the [Telegram channel](https://t.me/urbantransitmesh) for the daily brief and alerts.
3. Save the offline map file from the latest post in case the internet goes down.

> ⚠️ Reports come from public sources and are mostly unverified. This is a tool to stay aware, not an official warning system. Always follow local emergency guidance.

---

<div dir="rtl" align="right">

## سوسو چیست؟

سوسو یعنی نور کوچکی که در تاریکی آرام و پیوسته روشن می‌ماند؛ آن‌قدر که راه را ببینی، بی‌آنکه توجه کسی را جلب کنی. در انگلیسی اسمش Quiet Lantern است، یعنی «فانوس آرام». وقتی اخبار ایران پرسروصدا، ترسناک و پر از شایعه است، سوسو تصویری کوتاه و آرام از آنچه واقعاً گزارش می‌شود به شما می‌دهد تا شما و خانواده‌تان با آرامش بیشتری تصمیم بگیرید.

**چه کار می‌کند**

- 🗺️ **نقشه زنده** گزارش‌ها در سراسر ایران: حملات، هشدارهای تخلیه، ایست‌های بازرسی، هشدارهای حریم هوایی و موارد دیگر؛ هر ساعت دو بار به‌روز می‌شود.
- 📊 **سطح خطر در یک نگاه**: سطح فعالیت میدانی (کم / افزایش‌یافته / زیاد / شدید) و احتمال از سرگیری درگیری در ۷ و ۳۰ روز آینده بر اساس بازارهای پیش‌بینی.
- ☀️ **یک خلاصه صبحگاهی** در تلگرام ساعت ۸ صبح به وقت تهران، به فارسی و انگلیسی.
- 🚨 **هشدار فقط وقتی لازم است**: هشدار تخلیه جدید، افزایش ناگهانی حملات، یا تغییر شدید احتمال‌ها. بدون پیام اضافه.
- 📴 **کار بدون اینترنت**: هر پست یک فایل نقشه دارد که بدون اینترنت، حتی داخل تلگرام، باز می‌شود.
- 🔒 **بدون ردیابی**: بدون کوکی، بدون آمارگیر، بدون نیاز به حساب کاربری.

**نحوه استفاده**

۱. [داشبورد](https://airsolitude.github.io/quiet-lantern/) را باز کنید (زبان را از بالای صفحه روی فارسی بگذارید).
۲. برای خلاصه روزانه و هشدارها به [کانال تلگرام](https://t.me/urbantransitmesh) بپیوندید.
۳. فایل نقشه آفلاین آخرین پست را ذخیره کنید تا اگر اینترنت قطع شد، در دسترس باشد.

> ⚠️ گزارش‌ها از منابع عمومی می‌آیند و بیشترشان تأییدنشده‌اند. این ابزار برای آگاه ماندن است، نه یک سامانه هشدار رسمی. همیشه از دستورالعمل‌های امدادی محلی پیروی کنید.

</div>

---

## Share it · به اشتراک بگذارید

If this helps you, ⭐ star the repo and share the dashboard or the channel with family and friends inside Iran.
اگر مفید بود، به مخزن ⭐ ستاره بدهید و داشبورد یا کانال را با خانواده و دوستانتان در ایران به اشتراک بگذارید.

`#Iran` `#ایران` `#OSINT` `#CivilianSafety` `#امنیت` `#IranNews` `#اخبار_ایران`

---

## How it works (technical)

Open-source situational awareness for Iran. The project aggregates geolocated civilian-safety reports, computes a rule-based ground activity indicator, and tracks market-implied probabilities of renewed hostilities. The web dashboard refreshes twice an hour. The Telegram channel gets one daily update at 08:00 Tehran and immediate alerts when something changes sharply.

## Data sources

| Source | Content | Access |
|---|---|---|
| field reports | Geolocated reports: evacuation notices, attacks, strikes, field and citizen reports, checkpoints, force gatherings, protests, maritime events, airspace notices, earthquakes | Public API (``) |
| News outlets | Iran-related headlines from Al Jazeera, BBC News, BBC Persian, Reuters, AP, news outlet, DW | RSS (Reuters and AP via Google News) |
| Official channels | Statements by governments, leaders and international bodies: White House, Donald J. Trump on Truth Social (via the trumpstruth.org archive), US Department of War, Kremlin, UK Government, UN Press, UN News, IAEA | RSS / Atom |
| Party media | Positions of parties to the conflict: IRNA, Press TV, Fars News (IRGC-affiliated), Israel Defense Forces | RSS, Telegram public preview |
| OSINT and analysis | CTP-ISW Iran Update, ISW, Bellingcat, Eliot Higgins, Christiaan Triebert, Aric Toler, GeoConfirmed, Amwaj.media, OSINTdefender; on X (best-effort): OSINTdefender, Aurora Intel, Faytuks News, GeoConfirmed | Bluesky public API, Telegram public preview, X public embed timeline |
| Polymarket | US–Iran and Israel–Iran "ceasefire continues through <date>?" contracts | Public Gamma API, no key |

Statements and OSINT posts are collected by `src/statements.py` with no account and no API key. A post is kept when it names Iran or a regional actor together with a conflict term, or a conflict-specific term on its own (IRGC, Hormuz, Natanz, Hezbollah, ...). The key point is the post's own lead text with links, hashtags and emoji removed; nothing is summarised by AI or rewritten. Window: 24 hours, 72 hours for official channels. Claims are the source's own and unverified; party media is labelled as such. X has no free API, so its public embed timeline is tried and skipped when rate-limited. Accounts with a record of state-aligned propaganda are excluded.

Optional AI-assisted key developments (`src/ai_digest.py`): when the repository secret `OPENROUTER_API_KEY` is set, the collected items are sent as a numbered list to a model on OpenRouter, which returns 3 to 6 key developments in English and Persian. Every point must cite item numbers; uncited points are discarded, and each point links to its cited sources. The prompt forbids added facts, predictions and probabilities, and requires attribution of party and official claims. Model chain: `z-ai/glm-5.3:free`, `google/gemma-4-31b-it:free`, then `deepseek/deepseek-v4.1-flash` (paid, about $0.05 / $0.48 per million input / output tokens). Override with `OPENROUTER_MODELS`. Page-only refreshes skip the call to stay within the free tier (50 requests per day without purchased credits). Without a key, or if every model fails, the brief uses the rule-based key points only.

Most field reports reports are unverified citizen and field submissions. Items flagged as verified are verified by the source, not by this project. If the API is unavailable, the cycle is marked `live=false` and nothing is published; no data is synthesised.

## Outputs

### Map update (`.github/workflows/broadcast.yml`)
1. `src/fetch_reports.py`: reports from the last 24 hours to `data/active_zones.json` and `data/scrape_meta.json`. Tunable with `MESH_LOOKBACK_HOURS` and `MESH_MAX_ITEMS`.
2. `src/fetch_traffic.py`: optional air and maritime traffic layer from the feed's own feeds. Hidden by default and unclassified. Never blocks the run.
3. `src/build_base_map.py`: Folium map on OpenStreetMap tiles, one toggleable layer per report type, bilingual popups, source-provided danger radii.
4. `src/build_offline_map.py`: builds `mesh_map_offline.html`, a single self-contained file with Leaflet, a vector base map (Natural Earth borders and cities, geoBoundaries provinces) and the reports. It renders with no network, including in Telegram's file viewer.
5. `src/generate_snapshot.py`: PNG snapshot with a Gregorian / Solar Hijri timestamp.
6. `src/news_brief.py` (page mode): refreshes indicators and probabilities for the dashboard. Posts nothing.
7. `src/build_site.py`: builds the dashboard from `site/template.html`, deployed with `actions/deploy-pages`.
8. `src/broadcast_telegram.py`: posts the snapshot and the offline map. The caption carries the date in both calendars, the Tehran and UTC time, report counts by type, the activity level and the probabilities.

Schedule: dashboard refresh at minute 17 (`mode=full`, with the AI digest) and minute 47 (`mode=page`, no AI call) of every hour; neither posts. The Telegram map post runs once a day at 04:32 UTC, 08:02 Tehran (`mode=post`), right after the daily brief. The dashboard shows the age of its data and flags it as delayed after 2 hours.

### Scheduler (`.github/workflows/scheduler.yml`, `src/scheduler.py`)

GitHub's built-in cron is best-effort. On this repository the hourly map run fired only every 6 to 10 hours, so the map and brief workflows no longer carry their own `schedule:`. Instead one scheduler run stays up for about 5 h 40 min, dispatches each run at its minute through the `workflow_dispatch` API (using the job's `GITHUB_TOKEN` with `actions: write`), then starts its successor. A backstop cron (`3 */4 * * *`) restarts the chain if it ever stops; an older scheduler exits as soon as a newer one is running, so runs are never sent twice. Test it with `dry_run=true` and a short `minutes` value: it then dispatches dry runs on its own branch and starts no successor.

An alternative that needs no long-running job is an external cron service (for example cron-job.org) calling the same dispatch API with a fine-grained token limited to Actions on this repository.

### Situation brief (`.github/workflows/news-brief.yml`)
`src/news_brief.py` produces a structured brief: header with date (Gregorian and Solar Hijri) and time (IRST and UTC), summary, probability table, ground indicators, key reporting, statements and OSINT (balanced across official, OSINT and party media), and a Persian summary.
- Daily brief: 08:00 Tehran (04:30 UTC; 06:30 Israel; 23:30 Washington in winter). It follows the US working day and evening statements and the Israeli evening security cabinet, and reaches readers in Iran in the morning.
- Alert checks every 15 minutes. An alert is posted immediately only on a change since the previous check:
  - the activity level rises to High or Severe,
  - a new evacuation notice,
  - 3 or more airspace notices over Iran in 24 hours, rising,
  - a kinetic surge: at least 3 times the 6-day daily mean and 20 or more reports in 24 hours, newly reached,
  - the 7-day market-implied probability rises 15 points or more since the last post, to 35% or more.
- The same kind of alert repeats at most every 6 hours. Check runs call the AI digest only when they post.

## Methodology

### Ground activity indicator
A rule-based, descriptive score. It is not a forecast.
- Kinetic reports (attack, strike, field, maritime) in the last 24 hours against the daily mean of the previous 6 days: +1 at 1.5x, +2 at 3x.
- Evacuation notices in the window: +2.
- Airspace notices in the window: +1.
- Escalatory headlines: +1 at 5 or more, +2 at 15 or more. -1 when de-escalatory headlines are 5 or more and exceed half the escalatory count.
- Levels: Low (0 to 1), Elevated (2 to 3), High (4 to 5), Severe (6 or more).

All inputs are published with every brief and in `data/brief.json`.

### Probability of renewed hostilities (`src/war_odds.py`)
- Probability = 1 - price of Yes on the ceasefire contract whose resolution date is closest to 7 and 30 days ahead.
- Window: within 4 days for the 7-day horizon and 18 days for the 30-day horizon. Contracts resolving on or after the horizon are preferred.
- Contracts under $5,000 volume are excluded.
- Figures are market-implied estimates from traders' pricing, not an assessment by this project. Each figure links to its contract.

## Dashboard
- Single static page (`site/template.html`), data embedded at build time; no framework, no web fonts, no third-party scripts.
- English and Persian (RTL, Persian digits, Solar Hijri date); the date and clock follow the selected language.
- Light, dark and system themes, chosen before first paint. Declares `color-scheme` and `darkreader-lock`, so Dark Reader defers to the native dark theme.
- Navigation and controls use a translucent glass material (backdrop blur, saturation and specular edge light) in plain CSS, with a solid fallback where backdrop filters or transparency are unavailable or reduced.
- Fonts: SF Pro and SF Arabic on Apple devices; elsewhere self-hosted Inter and Vazirmatn (SIL OFL), downloaded only when the system has no SF fonts.
- Interactive map: self-hosted Leaflet with a canvas renderer, loaded only when the map approaches the viewport. Report filters apply to the map; selecting a report flies to it. The self-contained offline map remains available as a download.
- Odds over time: daily market-implied chance of hostilities within 7 and 30 days for US–Iran and Israel–Iran since December 2025 (`src/odds_history.py`, self-hosted uPlot). Range buttons, drag to zoom, double-click to reset, touch readout on phones. Each day's value is interpolated between Polymarket contract deadlines (log survival) to exactly 7 or 30 days ahead; days with no comparable open contract are gaps.
- Privacy, disclaimer and license sections on the page. No cookies, analytics or tracking; language and theme are kept in local storage only.

## Setup
- Repository secret: `TELEGRAM_BOT_TOKEN`. The bot must be an admin of the channel with permission to post.
- The channel ID (`@urbantransitmesh`) is set as `TELEGRAM_CHAT_ID` in both workflow files.
- Pages: Settings > Pages > Source: GitHub Actions.
- Optional: secret `OPENROUTER_API_KEY` (Settings > Secrets and variables > Actions) to enable AI-assisted key developments.

## Manual runs
Actions > Hourly Map Update > Run workflow:
- `dry_run`: build everything without posting or deploying.
- `telegram_check`: verify the token, the channel and the bot's admin rights. Posts nothing.

## Limitations
- Report locations and content come from the source and are largely unverified.
- The offline map's built-in base map is simplified (borders, provinces, major cities). Street detail needs a connection.
- The odds history stitches many short contracts; contract wording changed over the year (strike, ceasefire continues, ceasefire broken), so the series is comparable in kind, not identical in definition.
- Map marker sizes are drawn in screen pixels; danger radii, where the source gives one, are drawn in metres.
- Statement and OSINT key points are extracted by rule, not read by an analyst; relevance filtering can miss items or keep marginal ones. X content is available only when its public embed is not rate-limited.

## Contributing

Issues and pull requests are welcome: new reliable sources, translation fixes, and map improvements especially. Please never post personal details or exact locations of people in issues.

## License
Source code: [MIT](LICENSE). Data, text and map content remain the property of their sources and are subject to their terms. Map data © OpenStreetMap contributors (ODbL). Leaflet is BSD-2-Clause (`site/vendor/LEAFLET-LICENSE`).
