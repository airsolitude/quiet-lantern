# Technical documentation

This page is for developers and researchers. For a plain overview, see the [README](../README.md).

## Overview

Open-source situational awareness for Iran. The project aggregates geolocated civilian-safety reports, computes a rule-based ground activity indicator, and tracks market-implied probabilities of renewed hostilities. The web dashboard refreshes every hour. The Telegram channel gets one daily update at 08:00 Tehran and immediate alerts when something changes sharply.

## Data sources

| Source | Content | Access |
|---|---|---|
| Location reports | Geolocated civilian-safety reports: evacuation notices, attacks, strikes, field and citizen reports, airspace notices, earthquakes | API whose address is kept in the repository secrets `FEED_API` and `FEED_ORIGIN` |
| News outlets | Iran-related headlines from Al Jazeera, BBC News, BBC Persian, Reuters, AP, DW | RSS (Reuters and AP via Google News) |
| Official channels | Statements by governments, leaders and international bodies: White House, Donald J. Trump on Truth Social (via the trumpstruth.org archive), US Department of War, Kremlin, UK Government, UN Press, UN News, IAEA | RSS / Atom |
| Party media | Positions of parties to the conflict: IRNA, Press TV, Fars News, Israel Defense Forces | RSS, Telegram public preview |
| OSINT and analysis | CTP-ISW Iran Update, ISW, Bellingcat, Eliot Higgins, Christiaan Triebert, Aric Toler, GeoConfirmed, Amwaj.media, OSINTdefender; on X (best-effort): OSINTdefender, Aurora Intel, Faytuks News, GeoConfirmed | Bluesky public API, Telegram public preview, X public embed timeline |
| Polymarket | US–Iran and Israel–Iran "ceasefire continues through <date>?" contracts | Public Gamma API, no key |
| GDELT 2.0 DOC API | Daily volume and tone of Iran conflict coverage, for the escalation forecast | Public API, no key |
| Brent oil price | FRED `DCOILBRENTEU` (mirror: github.com/datasets/oil-prices), for the escalation forecast | Public CSV, no key |

Statements and OSINT posts are collected by `src/statements.py` with no account and no API key. A post is kept when it names Iran or a regional actor together with a conflict term, or a conflict-specific term on its own (Hormuz, Natanz, ...). The key point is the post's own lead text with links, hashtags and emoji removed; nothing is summarised by AI or rewritten. Window: 24 hours, 72 hours for official channels. Claims are the source's own and unverified; party media is labelled as such. X has no free API, so its public embed timeline is tried and skipped when rate-limited.

Optional AI-assisted key developments (`src/ai_digest.py`): when the repository secret `OPENROUTER_API_KEY` is set, the collected items are sent as a numbered list to a model on OpenRouter, which returns 3 to 6 key developments in English and Persian. Every point must cite item numbers; uncited points are discarded, and each point links to its cited sources. The prompt forbids added facts, predictions and probabilities, and requires attribution of party and official claims. Model chain: `z-ai/glm-5.3:free`, `google/gemma-4-31b-it:free`, then `deepseek/deepseek-v4.1-flash` (paid, about $0.05 / $0.48 per million input / output tokens). Override with `OPENROUTER_MODELS`. Page-only refreshes skip the call to stay within the free tier (50 requests per day without purchased credits). Without a key, or if every model fails, the brief uses the rule-based key points only.

Safety filter: only the categories above are republished (`src/feed.py`), and a text filter (`src/policy.py`, the one place that decides what is withheld from reports, headlines, statements and the digest; checks in `tests/test_policy.py`) keeps out anything beyond general civilian-safety information before it reaches the map, the dashboard or Telegram. Most reports are unverified citizen and field submissions. Items flagged as verified are verified by the source, not by this project. If the API is unavailable, the cycle is marked `live=false` and nothing is published; no data is synthesised.

## Outputs

### Map update (`.github/workflows/broadcast.yml`)
1. `src/fetch_reports.py`: reports from the last 24 hours to `data/active_zones.json` and `data/scrape_meta.json`. Tunable with `MESH_LOOKBACK_HOURS` and `MESH_MAX_ITEMS`.
2. `src/build_base_map.py`: Folium map on OpenStreetMap tiles, one toggleable layer per report type, bilingual popups, source-provided danger radii.
3. `src/build_offline_map.py`: builds `mesh_map_offline.html`, a single self-contained file with Leaflet, a vector base map (Natural Earth borders and cities, geoBoundaries provinces) and the reports. It renders with no network, including in Telegram's file viewer.
4. `src/generate_snapshot.py`: PNG snapshot with a Gregorian / Solar Hijri timestamp.
5. `src/news_brief.py` (page mode): refreshes indicators and probabilities for the dashboard. Posts nothing.
6. `src/build_site.py`: builds the dashboard from `site/template.html`, deployed with `actions/deploy-pages`.
8. `src/broadcast_telegram.py`: posts the snapshot and the offline map. The caption carries the date in both calendars, the Tehran and UTC time, report counts by type, the activity level and the probabilities.

Schedule: dashboard refresh at minute 17 of every hour (`mode=full`, with the AI digest); it does not post. The Telegram map post runs once a day at 04:32 UTC, 08:02 Tehran (`mode=post`), right after the daily brief. The dashboard shows the age of its data and flags it as delayed after 2 hours.

### Escalation forecast (`src/forecast.py`, `src/forecast_data.py`, `src/escalation_detect.py`)

The chance that a new round of strikes involving Iran starts within 24 hours, 7 days and 30 days, from market odds,
news coverage volume and tone, and the oil price. Definition, inputs, model, walk-forward backtest and limits:
[FORECAST.md](FORECAST.md).

- Hourly (`mode=full`, step "Escalation forecast"): `python src/forecast.py --auto` refreshes the last 21 days of
  inputs, runs the strike-day check, refits when the model is more than 7 days old (about 7 s), and writes
  `data/forecast.json`. Other modes run `--carry`: they copy the published `forecast.json`, `forecast_model.json`,
  `forecast_features.json` and `events_auto.json` and publish them unchanged. The step is `continue-on-error` with a
  4-minute limit; expected run time 30–70 s, most of it GDELT (given 50 s; the last reading is kept when it does
  not answer).
- Strike-day check (`src/escalation_detect.py`, `data/events_auto.json`): records a strike day only when at least
  two independent signals agree (field reports on land in Iran, airspace notices, strike headlines from 2 or more
  outlets in the news_brief feeds, a jump in a Polymarket strike contract), and otherwise moves `checked_through`
  to yesterday, so the forecast's state never goes stale. The hand-kept `data/forecast_events.csv` stays the
  verified layer and the only training labels. Stored: outlet names, counts and contract groups; no text or places.
- Page: three numbers, one plain sentence and the main inputs in the status card; ranges and method behind
  "Range and method"; the backtest under About ("How accurate is the escalation forecast?", `#accuracy`).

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
- Kinetic reports (attack, strike, field) in the last 24 hours against the daily mean of the previous 6 days: +1 at 1.5x, +2 at 3x. Both numbers count the same thing, the reports this page publishes, kept for 8 days in `data/report_history.json` (`src/report_history.py`; a short hash, the category and the time, no text or location). Until 3 days of baseline are recorded, the page and the brief say "baseline still building", give no ratio, and kinetic reports add at most +1, at 10 or more reports in 24 hours.
- Evacuation notices in the window: +2.
- Airspace notices in the window: +1.
- Escalatory headlines: +1 at 5 or more, +2 at 15 or more. -1 when de-escalatory headlines are 5 or more and exceed half the escalatory count.
- Levels: Low (0 to 1), Elevated (2 to 3), High (4 to 5), Severe (6 or more).

All inputs are published with every brief and in `data/brief.json`.

History fallback (`.hist-cache/`): `data/report_history.json`, `data/flight_history.json` and `data/events_auto.json`
continue from the copies published with the page. When the published copy cannot be fetched (3 tries), the copy the
previous workflow run saved to the Actions cache is used instead: the workflow restores `.hist-cache/` (key
`hist-<run_id>-<attempt>`, restore prefix `hist-`) before the brief step and saves it after the build, on every run
that is not a dry run. Without either copy the report baseline starts again ("baseline still building" for 3 days).

### Flights over Iran (`src/flights.py`)
- Source: [adsb.lol](https://www.adsb.lol/) API (`https://api.adsb.lol`), data under the Open Database License (ODbL 1.0), credited on the map and under About.
- Only the hourly page run (`mode=full`) calls the API: 7 area queries (`/v2/point/{lat}/{lon}/250`) whose circles cover Iran, and the state-aircraft list (`/v2/mil`), 8 calls a run, about 200 a day against 500 a day per IP without a key. Other runs (`--carry`) publish the last data unchanged. Visitors' browsers never call adsb.lol.
- Civilian flights over Iran: aircraft in the air (not on the ground, position under 2 minutes old) inside a simplified outline of Iran (Natural Earth 1:50m), counted once per aircraft. One count per UTC hour is kept for 8 days in `data/flight_history.json` (counts only). Once 3 days exist, the count is compared with the mean at the same hour on up to 7 previous days. A fall to half or less, from a mean of 5 or more, lifts the airspace signal to Elevated; the row itself is supporting information and is not counted as a signal.
- Unusual flights (`data/flights.json`, loaded with the Map tab): aircraft in the air within Iran's bounding box plus about 150 km that squawk 7500, 7600 or 7700 or report an emergency status ("Emergency code"), or that are on the adsb.lol state-aircraft list ("State aircraft"). Callsign, type, altitude, position and last-seen time as reported.
- Coverage: positions come from volunteer receivers, and coverage over Iran is partial, so counts are a lower bound.
- Fail soft: if adsb.lol errors or rate-limits, the last data is kept with its own time and marked delayed; the page shows "flight data delayed".

### Probability of renewed hostilities (`src/war_odds.py`)
- Probability = 1 - price of Yes on the ceasefire contract whose resolution date is closest to 7 and 30 days ahead.
- Window: within 4 days for the 7-day horizon and 18 days for the 30-day horizon. Contracts resolving on or after the horizon are preferred.
- Contracts under $5,000 volume are excluded.
- Figures are market-implied estimates from traders' pricing, not an assessment by this project. Each figure links to its contract.

## Dashboard
- Single static page (`site/template.html`, with its stylesheet and scripts in `site/app/`, inlined at build time where the template names them), data embedded at build time; no framework, no CDN, no third-party scripts. `build_site.py` strips comments and indentation from the inline CSS and JS.
- Layout: a status card on top (activity level in plain words, what it means, the escalation forecast, evacuation and airspace notices; a pill says Live, Delayed or No live feed and how long ago the data was compiled, or Offline when the page opens from its saved copy), then five sections as tabs: Overview, Map, Reports, News, About. The header is one floating glass bar, inset from the window edges, and always one line: sidebar button, brand, the sections (tablets and wide screens, with the sidebar closed), the time in Tehran, appearance and language. When they do not fit (measured in `fitBar`, `site/app/boot.js`, on load, resize, language change and sidebar change, which sets `html[data-hd]`), the time goes first, then appearance, language and the time move into a "more" menu (a small glass popover; Escape, a tap outside or leaving it closes it and focus returns to its button), then the sections show as icons (their names stay as accessible names and tooltips), then the brand name. On phones the sections are a floating tab bar at the bottom. A sidebar opens from the button at the start of the header (labelled in both languages, `aria-expanded`); it is closed by default at every width, is inert while closed, and is one glass panel on the leading edge (right in Persian). It holds the ground activity level with its freshness, the forecast's 24 h, 7 d and 30 d figures, the sections, shortcuts (escalation forecast, early-warning signals, preparedness steps, sources and method, offline use, which opens a sheet about the saved copy, the offline map and the Telegram channel), share link and Telegram, and appearance and language. The chosen section sits on the raised segmented-control pill (white in light, grey in dark) that slides between rows (and between tabs in the header and tab bar). From 1000 px wide the content makes room for the sidebar, the sections, appearance and language leave the header (they are in the sidebar) and the choice is remembered in local storage; on narrower screens it opens over the page with a light backdrop (the page behind is inert, the phone tab bar slides away), closes with Escape, a tap outside or a choice, returns focus to the header button, and is not remembered. Tabs work with the keyboard (arrow keys follow the reading direction, Enter or Space opens), are deep-linkable (`#map`, `#reports`, `#news`, `#about`, and ids such as `#prepare`, `#forecast` or `#privacy`) and the last one used is remembered in local storage.
- Motion: one spring-like curve (`--ease`, cubic-bezier(.32,.72,0,1), 420 ms) for movement and a short ease-out (200 ms) for fades. The sidebar slides in from the leading edge and fades; the content and the header items move with it by transform (FLIP, Web Animations), and the glass is redrawn every frame while anything moves, at each bar's current opacity, then idles. The selection pill slides; sections rise 10 px and fade in; sheets and the menu grow in from their origin; a change of appearance cross-fades (View Transitions, where supported); rows, tabs and buttons give hover and press feedback. Only transform and opacity animate (the pill also changes width). Reduce Motion makes every change instant.
- Fast first paint: a small first-paint payload and script sit right after the status card, so the level, last update and latest reports render before the rest of the page arrives. Leaflet and map tiles load only when the Map tab is opened; uPlot and the odds history load only when the chart nears the screen. Inactive sections render in idle time.
- English and Persian (RTL, Persian digits, Solar Hijri date); the date and clock follow the selected language. Layout uses logical CSS properties throughout.
- Type scale (CSS variables, in rem so text follows the browser's text-size setting): 13 px footnote for timestamps and badges, 15 px for labels and secondary lines, 17 px body, 20 px headings (22 px wide), 28 px numbers (34 px wide), the level word 40 px (44 px wide). Weights 400 and 600. Tab and header labels stop growing at a set size so the bars keep their shape; at large text sizes on a phone the three-column figures stack. Each card has one heading, its numbers and at most one supporting line; explanations of each card are under About → Methodology.
- Appearance: Auto (follows the system), Light or Dark, from a segmented control in the header, the "more" menu when the header is narrow, or the sidebar. The choice is kept in local storage and applied by a small script in the head before the first paint, which also sets the `theme-color` meta; the offline map follows the same saved choice when opened from the site. Declares `color-scheme` and `darkreader-lock`, so Dark Reader defers to the native dark theme. Colours are semantic tokens (`--bg-grouped`, `--bg-cell`, `--label`, `--label-2`, `--label-3`, `--placeholder`, `--separator`, `--fill-2`, `--accent`, `--accent-fill`, `--accent-text`, `--seg-on`, `--seg-sh`, `--amber`, `--red`, `--green`, `--glass`) with light, dark and Increase Contrast values; softened, never pure white or black. Blue, the colour of the buttons and links, marks links, info buttons, chips and map pins. Navigation is neutral: the selected section in the sidebar, header tabs and phone tab bar, and the open sidebar button, sit on the same raised pill as the chosen segment of the appearance and language switches (`--seg-on`, shadow and rim `--seg-sh`, primary text), and section icons use the secondary label colour; amber, red and green only the elevated, high and normal states; the odds chart's two series are blue (`--chart-1`) and plum (`--chart-2`), chosen to stay apart for every colour vision type and at 3:1 or more against the card in both appearances, and also differ by line (solid, dashed).
- Liquid Glass on cards and boxes, the header, the tab bars, the sidebar, the sheet, map controls and popups. The glass is rendered the way [iyinchao/liquid-glass-studio](https://github.com/iyinchao/liquid-glass-studio) renders it (MIT License, © 2024 Charles Yin): `site/app/glassgl.js` is a WebGL port of the studio's fragment shader with its default material settings. Per pixel: a rounded-rectangle distance field; inside a 20 px rim the background is bent by Snell's law (index of refraction 1.4, refraction distance 0.05, which shifts the backdrop by up to about 70 px at the very edge) and split by colour (dispersion 7); then a Fresnel brightening of the rim (range 20, hardness 30, factor 20), the studio's glare (range 90, hardness 30, factor 20, convergence 50, opposite side 80 %, angle 0), a 1 px darker edge and a soft shadow (10 px below, 25 px spread, 15 %) seen through the rim only. The Fresnel, glare and dark edge are scaled down from the studio's so the edge reads as glass rather than a bright outline (`--lgl-rim`: light 72 %, 50 %, 45 %; dark 32 %, 16 %, 30 %). Unlike the studio's default, the backdrop seen through the body is blurred so text reads cleanly: a separable Gaussian (15 taps) into a half-size copy, sigma 3 px for cards and 4 px for the header, tab bar and sidebar (`--lgl-blur`), crisp only in the outer rim where the refraction shows. The rim keeps a 20 % tint; further in, the glass thickens into a text backing (62 % light and 65 % dark on cards, 68 % on the header, tab bars and sidebar) so text holds 4.5:1 over the darkest point of the background. One canvas behind the page draws the background and every card's glass; a second canvas, between the page and the header, draws the header, tab bar and sidebar glass over the page, so content scrolling under them is bent and covered as under a real bar. It draws only when something moves (scroll, resize, a section, the appearance, a card's size), never on a timer. Controls inside a card (segments, chips, info and map buttons, search, Sources) are a lighter lens with tint and rim but no backdrop of their own, so glass never stacks on glass. Fallbacks: a CSS frosted glass (translucent fill, 6 px backdrop blur on cards and 20 px on the bars, Fresnel edge and a specular rim, kept faint in dark mode) when WebGL is missing, runs in software, or draws its first frame in more than 25 ms, with Data Saver, and on devices with under 3 GB of memory or under 4 cores; Reduce Transparency and Increase Contrast make every surface solid (with a border under Increase Contrast) and the background plain. `?glass=gl` and `?glass=css` force either renderer for testing.
- Background: a calm topographic field drawn by the back canvas: smooth value noise cut into 26 levels, each level a flat tone of the page colour in one of four muted hues (sand, sage, stone, slate), with contour lines and a heavier index line every fourth level; drawn once per window size and appearance. It gives the glass a contrasty backdrop to bend, as the studio's sample images do. Without WebGL the background is a contour field of Iran (the country outline from the offline map's Natural Earth base, inset and outset into contour lines), one SVG of about 2 KB gzipped used as a CSS mask so it takes the theme's colour.
- Secondary text sits behind an explicit tap rather than under every heading: an info button on a card opens a sheet with its notes (data freshness and the time in Tehran and UTC on the status card; how each signal is measured; contract dates and method for the odds; chart, map, flight and news notes), the forecast's drivers sit in its "Range, drivers and method" disclosure, source lines under news items appear with the Sources toggle, and the project links that were in the footer are under About. Signals at their normal level show only their value.
- Font: SF Pro and SF Arabic on Apple devices; elsewhere the system font for Latin text and self-hosted Vazirmatn (SIL OFL) for Persian, subset to Persian letters, digits and punctuation with weights 400 to 700 (`site/vendor/vazirmatn-fa.woff2`, about 30 KB), with `font-display: swap` so text never waits for it.
- Accessibility: skip link, visible focus rings, hit regions of at least 44 px on touch screens (small capsules extend their hit area), every text and background pair at 4.5:1 or more in both appearances, colour never the only cue (status words; the selected tab has a filled icon and a background; chart series differ by line style), reduced-motion, reduced-transparency, increased-contrast and forced-colours support, map region with a text summary that points to the Reports list.
- Shipping reports (vessels, tankers, ports) are kept. If the feed has a shipping category, it is shown as "Ships"; otherwise these stay field reports.
- Ship exclusion: a published report about a ship (from a "Ships" layer, or whose text names a vessel, tanker, freighter, cargo ship or IMO number; `feed.is_ship_report`) stays on the map and in the feed but is counted under `ship` in `data/report_history.json`, which is not a kinetic category. It never moves the ground activity level, the kinetic signal, the Telegram alerts or the strike-day check. The strike-day check also leaves out reports of explosions "from the direction of the sea" or offshore.
- Interactive map: self-hosted Leaflet with a canvas renderer in its own tab, sized to the screen, with full-screen mode. If the street tiles do not load (slow or filtered connection) a note says so, links the offline map and draws the self-hosted outline map (countries, Iran's provinces, lakes) under the report points. Report filters apply to the map; "Map" on any report opens the Map tab and flies to it. The self-contained offline map remains available as a download.
- Odds over time: daily market-implied chance of hostilities within 7 and 30 days for US–Iran and Israel–Iran since December 2025 (`src/odds_history.py`, self-hosted uPlot). Range buttons, drag to zoom, double-click to reset, touch readout on phones. Each day's value is interpolated between Polymarket contract deadlines (log survival) to exactly 7 or 30 days ahead; days with no comparable open contract are gaps.
- Offline copy: a service worker (`site/sw.js`) keeps the page, its data files and the self-hosted libraries in the browser. The page and data are fetched from the network first and fall back to the saved copy when the network fails or takes more than 6 seconds; nothing from other sites (map tiles, sources) is stored. The version check bypasses it.
- Low data: with Data Saver on, the odds chart (about 60 KB) waits for a tap and the cards skip the backdrop blur.
- Share: a Share link button uses the system share sheet, else copies the link, else shows it in a sheet with a note on sharing safely.
- Privacy, disclaimer and license sections under About. No cookies, analytics or tracking; language, appearance, sidebar choice and last-opened section are kept in local storage only.
- Design: reviewed and refined with the Apple design skill ([dickwu/apple-design-skill](https://github.com/dickwu/apple-design-skill), MIT License) against Apple's Human Interface Guidelines for accessibility, right-to-left, typography, colour, dark mode, layout, tab bars, charts and maps. Its `scripts/contrast.mjs` checks the stylesheet's text pairs at 4.5:1 in light and dark mode. The offline map (`src/build_offline_map.py`) uses the same tokens, rem text sizes and touch targets.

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
- Flight positions come from volunteer ADS-B receivers; coverage over Iran is partial and many aircraft are not seen.
- The offline map's built-in base map is simplified (borders, provinces, major cities). Street detail needs a connection.
- The odds history stitches many short contracts; contract wording changed over the year (strike, ceasefire continues, ceasefire broken), so the series is comparable in kind, not identical in definition.
- Map marker sizes are drawn in screen pixels; danger radii, where the source gives one, are drawn in metres.
- Statement and OSINT key points are extracted by rule, not read by an analyst; relevance filtering can miss items or keep marginal ones. X content is available only when its public embed is not rate-limited.
