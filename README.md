# Quiet Lantern

🌐 **Live dashboard:** https://airsolitude.github.io/quiet-lantern/  
📣 **Telegram:** [@urbantransitmesh](https://t.me/urbantransitmesh)

Hourly GitHub Actions pipeline that scrapes live marker data from field reports, renders a map, broadcasts a snapshot plus an offline HTML map to Telegram, and publishes a web dashboard to GitHub Pages via GitHub Actions.

## Pipeline
1. `src/fetch_reports.py` – reads the feed's public API (`/layers`, `/features/feed`, `/features/{id}`) for the last 24h of alerts: evacuation warnings, confirmed attacks, strikes, field and citizen reports, checkpoints, forces gatherings, protests, maritime events, airspace notices, earthquakes. Writes `data/active_zones.json` + `data/scrape_meta.json`. If the API fails the run is flagged `live=false`; nothing is ever invented. Tune with `MESH_LOOKBACK_HOURS` / `MESH_MAX_ITEMS`.
2. `src/build_base_map.py` – Folium map, one toggleable layer per alert type, bilingual popups, danger-radius circles when the source gives one.
   - `src/fetch_traffic.py` adds an optional Air traffic / Ship traffic layer (feed's own feeds, hidden by default, nothing classified or flagged). It never blocks the run.
3. `src/compile_offline.py` – inlines CSS/JS into `mesh_map_offline.html`.
4. `src/generate_snapshot.py` – timestamped PNG snapshot.
5. `src/broadcast_telegram.py` – sends both to Telegram (only when `live=true`).
6. Builds the dashboard (`src/build_site.py`) and deploys it with `actions/deploy-pages` (only when `live=true`).

Each run uploads its outputs as an artifact for 3 days.

## News brief (`news-brief.yml`)
`src/news_brief.py` pulls the last 24h from Al Jazeera, BBC Persian, BBC News, Reuters and AP (via Google News), news outlet and DW, keeps Iran-related stories, and works out an escalation level (Low / Elevated / High / Severe). The level compares the last 24h of field reports attack, strike and field reports, evacuation warnings and airspace notices with the prior 6-day average, plus escalation vs ceasefire wording in headlines. Every input is printed in the post. It's an indicator, not a prediction.
- Daily brief at 08:00 Tehran.
- Hourly checks 18:30–03:30 Tehran and every 2h otherwise. These post only when the activity level rises to High or Severe, or the 1-week chance that fighting resumes reaches 50%+ and is up 15+ points since the last post.

### Chance fighting resumes (`src/war_odds.py`)
Crowd odds from Polymarket's public "US x Iran" and "Israel x Iran" "ceasefire continues through <date>?" markets: chance = 1 − price of Yes, for the market closest to 1 week and 1 month ahead (markets under $5k volume are ignored). They're a market's estimate, not certainty, and each number links to its market. No API key is needed.

### Freshness
The full run (Telegram + page) is scheduled at :17 each hour and a page-only refresh at :47. GitHub still delays or drops some scheduled runs, so the page shows how old its data is and warns after 2 hours.

## Setup
- Repo secret: `TELEGRAM_BOT_TOKEN`. The channel (`@urbantransitmesh`) is set in the workflow files as `TELEGRAM_CHAT_ID`; the bot must be an admin of it.
- Settings → Pages → Source: **GitHub Actions**.

## Manual runs
Actions → *Offshore Pipeline* → Run workflow. Tick **dry_run** to build without broadcasting or deploying.
