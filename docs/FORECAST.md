# Escalation forecast

The overview's status card shows an **escalation forecast** (پیش‌بینی تشدید درگیری): the chance that a new
round of strikes involving Iran starts within 24 hours, 7 days and 30 days, each with a range, one plain-language
line and the three inputs that move it most. It is a statistical estimate from a small number of past events, not
a certainty and not an assessment by this project.

Code: `src/forecast_data.py` (inputs), `src/forecast.py` (backtest, fit, daily forecast).
Files: `data/forecast_events.csv` (labels), `data/forecast_features.json` (daily inputs since Oct 2023),
`data/forecast_model.json` (parameters and backtest), `data/forecast.json` (today's forecast, published with the page).

## What is forecast

**Escalation event** (a "round start"): the first day of strikes on Iranian territory by a state, or by Iran on
the territory, ships or bases of another state, after at least **7 days with no such strike**.

- Counted: air, missile and drone strikes by the US, Israel or another state on Iranian territory; Iranian
  missile and drone strikes on Israel, on Gulf states, Jordan, Iraq, Pakistan and others, and on US ships and
  bases in the region.
- Not counted: attacks on commercial ships, ship seizures, mines, drones shot down over the sea, covert
  assassinations, proxy attacks, debris from interceptions and statements without a strike.
- Several directions within one round (for example 13 June 2025 Israel–Iran, 21–22 June 2025 US strikes,
  23 June 2025 Iran on Al Udeid) are one round. They are listed in the project notes but are not separate labels,
  because within a round a "new start" is not a meaningful question.

`data/forecast_events.csv` lists every qualifying **strike day** from 1 January 2024, with its directions and
one source each, and marks round starts. Source: the dated strike log of
[mideastwarmap.com](https://mideastwarmap.com/en/archive/2026-12/) (each row links its own report from
Reuters, AP, Al Jazeera, Wikipedia and others), plus the January 2024 Iran–Pakistan strikes and three
Iraqi Kurdistan strike days from news reports. `complete_through` in the file header is the last day the list
is known to be complete; days after it are not used for training.

Rounds since January 2024 (15): 15 Jan 2024, 13 Apr 2024, 1 Oct 2024, 26 Oct 2024, 13 Jun 2025, 28 Feb 2026,
4 May 2026, 25 May 2026, 26 Jun 2026, 8 Jul 2026, 14 Aug 2026, 30 Aug 2026, 24 Sep 2026, 25 Oct 2026,
13 Dec 2026.

The forecast is made on **quiet days** (no qualifying strike in the 7 days up to and including the day). Labels
for day *t*: a round starts on day *t*+1 … *t*+*h* (*h* = 1, 7, 30). While a round is under way (`state:
"active"`), the page still shows the figures with a note that they describe a new round after a quiet week.

## Inputs

All free, with long public histories, read as of **12:00 UTC** on day *t* using only what was public then:

| Input (name on the page) | Source | Daily value used |
|---|---|---|
| market odds | Polymarket contracts on strikes between Iran and Israel / the US, both directions, and US/Israel ceasefire contracts (gamma API search, data-api price history; ~320 contracts) | Price at 12:00 UTC. Per direction, contracts are turned into a chance of a strike within 1 / 7 / 30 days by interpolating between deadlines (constant hazard, monotone fit, as in `src/odds_history.py`); directions are combined as 1 − Π(1 − p). |
| change in market odds | same | change of the 30-day market chance over 7 days (log-odds) |
| news coverage volume | GDELT 2.0 DOC API, `timelinevolraw`, query `iran (strike OR attack OR missile OR airstrike OR war)` | share of all monitored articles, mean of the 7 days to yesterday (log); and the 3-day share against its 60-day normal |
| news tone | GDELT 2.0 DOC API, `timelinetone`, same query | mean tone of the 3 days to yesterday, and its change against the previous ~4 weeks |
| oil price | Brent spot, FRED `DCOILBRENTEU` (mirror: github.com/datasets/oil-prices, EIA data) | 14-day log change, lagged 7 days because the series is published days late |

Missing values (no open contract, a GDELT outage, a holiday) are filled with the training mean; a separate flag
marks days without market odds. Google Trends, Flightradar24 and paid feeds are not used.

**Live-only inputs, not used yet:** airspace notices and field report counts (`data/brief.json`,
`data/report_history.json`) and civilian flight counts (`data/flight_history.json`) only have history from
December 2026. `data/forecast.json` carries today's values under `live_inputs` so they can be added to the model
once a year or so of history (and several rounds) exists.

## Model

Per horizon:

1. **Model**: logistic regression with strong L2 regularisation (C = 0.1) on standardised inputs, calibrated with
   Platt scaling fitted on out-of-fold scores (5 contiguous time blocks).
2. **Market odds alone**: the combined market chance as quoted (and, for comparison, a Platt-recalibrated version).
3. **Blend**: equal-weight average of the model and the quoted market odds on the log-odds scale.

The published method per horizon is chosen from the walk-forward backtest: the blend when it beats both, or comes
within 3% of the better one's log loss while beating the other (the market carries warnings about large, rare
events the model's short history cannot learn); otherwise the better of model and market. Longer horizons are
never shown lower than shorter ones.

**Range**: 10th–90th percentile over 100 bootstrap refits that resample whole rounds (for the model and blend).
When the published figure is market odds as quoted (currently 30 days), the range is the spread between the
market and the blend.

**Drivers**: each input's push on the 7-day log-odds against the long-run average (coefficient × standardised
value, weighted as in the published method); the three largest are shown with their direction.

## Backtest (walk-forward)

Each round from the 4th onward is predicted by a model fitted only on days whose outcome was known before the
period around that round began (periods are split halfway between rounds). 12 rounds were tested, from 13 Oct 2024
to 17 Dec 2026, about 550 quiet days per horizon. Lower is better.

| Horizon | Published method | Brier: published / market / base rate | Log loss: published / market / base rate | Model alone (Brier / log loss) |
|---|---|---|---|---|
| 24 h | blend | 0.0210 / 0.0214 / 0.0213 | 0.098 / 0.103 / 0.107 | 0.0210 / 0.098 |
| 7 d | blend | 0.0976 / 0.1047 / 0.1139 | 0.319 / 0.361 / 0.395 | 0.0950 / 0.311 |
| 30 d | market as quoted | 0.1393 / 0.1393 / 0.1945 | 0.434 / 0.434 / 0.581 | 0.2121 / 0.634 |

Honest reading:

- With 12 tested rounds the differences are within noise. Treat the scores as a sanity check, not proof.
- 24 hours: only 12 positive days. Everything is close to the base rate.
- 7 days: model and blend beat the market and the base rate. Most of the gain comes from news coverage volume,
  which separates the tense, frequent-exchange period of 2026 from calmer times.
- The model did **not** anticipate the largest, rarest rounds (26 Oct 2024, 13 Jun 2025, 28 Feb 2026):
  its own 7-day figure stayed at 5–9% before them, while market odds were 48% a week before 26 Oct 2024 and
  83% a week before 28 Feb 2026. That is why the published 7-day figure is the blend (37% a week before
  28 Feb 2026), although the model alone scores slightly better overall.
- 30 days: the model is worse than the base rate (the 2024–25 pattern, high coverage followed by a long lull,
  reversed in 2026). Market odds as quoted are best and are published.
- Calibration (7 days, blend): figures of 15–30% were followed by a round 35% of the time, 30–50% by 70%:
  in 2026 the forecast was too low when tension was high.
- The published method per horizon is chosen on the same backtest it is scored on (mild optimism).

Per-event lead-up (7-day figure, published blend, market alone in brackets) is in `data/forecast_model.json`
(`event_leads_7d`) and on the page under About → How accurate is this?

## Operations

- `.github/workflows/broadcast.yml`, `mode=full` (hourly): `python src/forecast.py --auto` refreshes the last
  21 days of inputs (open Polymarket contracts, one GDELT window, Brent), refits when the model is more than
  7 days old, and writes `data/forecast.json`. Other modes run `--carry` (publish the last forecast unchanged).
  The inputs, model and forecast are published with the page, and the next run continues from the published copy.
  Expected run time 30–60 s (GDELT answers slowly and limits callers to one request every 5 seconds; it is given
  50 s and the last reading is kept if it does not answer).
- Rebuild the inputs from scratch: `python src/forecast_data.py` (several minutes).
- Refit and backtest locally: `python src/forecast.py --train --offline` (about 10 s).
- **Keep `data/forecast_events.csv` current.** New strike days must be added by hand (with a source) and
  `complete_through` moved forward; otherwise the weekly refit learns nothing new, and after 14 days without an
  update `state` becomes `"unknown"`.

## Wording

The page calls it a statistical estimate, uses neutral input names (market odds, news coverage volume, news tone,
oil price, airspace notices) and no alarm colours. The events file uses neutral direction labels.
