# Quiet Lantern

Hourly GitHub Actions pipeline that scrapes live marker data from field reports, renders a map, broadcasts a snapshot plus an offline HTML map to Telegram, and publishes the map to the `gh-pages` branch.

## Pipeline
1. `src/fetch_reports.py` – Playwright intercepts the site's JSON responses and writes `data/active_zones.json` + `data/scrape_meta.json`. It never invents markers; if nothing live is captured the run is flagged `live=false`.
2. `src/build_base_map.py` – Folium map (adds a "no live data" banner when applicable).
3. `src/compile_offline.py` – inlines CSS/JS into `mesh_map_offline.html`.
4. `src/generate_snapshot.py` – timestamped PNG snapshot.
5. `src/broadcast_telegram.py` – sends both to Telegram (only when `live=true`).
6. Deploys `mesh_map_offline.html` to `gh-pages` (only when `live=true`).

Each run uploads its outputs as an artifact for 3 days.

## Setup
- Repo secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
- Settings → Pages → deploy from branch `gh-pages`.

## Manual runs
Actions → *Offshore Pipeline* → Run workflow. Tick **dry_run** to build without broadcasting or deploying; tick **probe** to run the API discovery script.
