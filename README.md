# Quiet Lantern

Hourly GitHub Actions pipeline that scrapes live marker data from field reports, renders a map, broadcasts a snapshot plus an offline HTML map to Telegram, and publishes the map to the `gh-pages` branch.

## Pipeline
1. `src/fetch_reports.py` – reads the feed's public API (`/layers`, `/features/feed`, `/features/{id}`) for the last 24h of alerts: evacuation warnings, confirmed attacks, strikes, field and citizen reports, checkpoints, forces gatherings, protests, maritime events, airspace notices, earthquakes. Writes `data/active_zones.json` + `data/scrape_meta.json`. If the API fails the run is flagged `live=false`; nothing is ever invented. Tune with `MESH_LOOKBACK_HOURS` / `MESH_MAX_ITEMS`.
2. `src/build_base_map.py` – Folium map, one toggleable layer per alert type, bilingual popups, danger-radius circles when the source gives one.
   - `src/fetch_traffic.py` adds an optional Air traffic / Ship traffic layer (feed's own feeds, hidden by default, nothing classified or flagged). It never blocks the run.
3. `src/compile_offline.py` – inlines CSS/JS into `mesh_map_offline.html`.
4. `src/generate_snapshot.py` – timestamped PNG snapshot.
5. `src/broadcast_telegram.py` – sends both to Telegram (only when `live=true`).
6. Deploys `mesh_map_offline.html` to `gh-pages` (only when `live=true`).

Each run uploads its outputs as an artifact for 3 days.

## Setup
- Repo secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
- Settings → Pages → deploy from branch `gh-pages`.

## Manual runs
Actions → *Offshore Pipeline* → Run workflow. Tick **dry_run** to build without broadcasting or deploying.
