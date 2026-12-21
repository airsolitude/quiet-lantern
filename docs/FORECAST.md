# Escalation forecast

The overview's status card shows an **escalation forecast** (پیش‌بینی تشدید درگیری): the chance that a new
round of strikes involving Iran starts within 24 hours, 7 days and 30 days, with one plain-language line and the
inputs that move it most on one line. The likely range sits behind "Range and method". It is a statistical estimate from a small number of past events, not
a certainty and not an assessment by this project.

Code: `src/forecast_data.py` (inputs), `src/forecast.py` (backtest, fit, daily forecast),
`src/escalation_detect.py` (hourly strike-day check).
Files: `data/forecast_events.csv` (verified labels, kept by hand), `data/events_auto.json` (days found by the hourly
check), `data/forecast_features.json` (daily inputs since Oct 2023), `data/forecast_model.json` (parameters and
backtest), `data/forecast.json` (today's forecast). All are published with the page.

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
is known to be complete; days after it are not used for training. This list is the **verified layer**: the hourly
check below never changes it.

Rounds since January 2024 (15): 15 Jan 2024, 13 Apr 2024, 1 Oct 2024, 26 Oct 2024, 13 Jun 2025, 28 Feb 2026,
4 May 2026, 25 May 2026, 26 Jun 2026, 8 Jul 2026, 14 Aug 2026, 30 Aug 2026, 24 Sep 2026, 25 Oct 2026,
13 Dec 2026.

## Hourly strike-day check (`src/escalation_detect.py`)

Every hourly `mode=full` run checks the last 24 hours for a new strike day, so the forecast's state ("quiet" or
"active") stays current without anyone editing the verified list. A strike day is recorded in
`data/events_auto.json` only when **at least two independent signals** agree:

| Signal | Fires when |
|---|---|
| field reports | published field reports of explosions or strikes **on land in Iran** (reports about ships or the sea are left out), at least max(15, 3 × the 6-day mean) over 3 or more provinces; while the 6-day baseline is still building, 30 or more over 4 or more provinces |
| airspace notices | 3 or more in 24 hours, or one that closes airspace |
| headlines | the news_brief feeds (Reuters, AP, Al Jazeera, BBC, DW; BBC News and BBC Persian count as one outlet): a strike headline from **2 or more outlets**. Threats ("must strike", "warns"), analysis, anniversaries, accidents, proxy and other wars, and attacks on commercial shipping do not count |
| market | a Polymarket strike contract (either direction) jumps to 85% or more from under 60% 12–48 hours before, at least 30 hours before its deadline; a "ceasefire holds" / "no strike" contract falling the same way counts too. A contract resolving Yes early does this |

Each record keeps the day (Tehran date of the earliest signal), the signals, the outlet names or "Polymarket",
a confidence (`medium` for 2 signals, `high` for 3 or more) and whether it is a round start (no strike day,
verified or detected, in the 7 days before). Only names and counts are stored: no headline or report text and no
places. Days with a single signal are kept for 14 days under `watch`, for transparency only.

When a run finds nothing, `checked_through` moves to yesterday (Tehran). The state uses the verified list up to its
`complete_through` and the detected days after it, and is "unknown" only when neither has been checked for 14 days
(for example when the workflow stops running). A run that can read fewer than two of the four sources does not
move `checked_through`.

**Training still uses only the verified list.** The check misses many small rounds (below), and a missed round
would be learned as a quiet day.

**Backtest of the check.** Field reports and airspace notices only have a few days of history, so only headlines
and market contracts could be tested, against the verified list:

- Headlines (Google News archive, the same five outlets, 560 sampled days: all 131 verified strike days, 414 quiet
  days of which 160 were held out from tuning, and the 5 days 17–21 Dec 2026): fired on 53 of 131 strike days
  (40%) and on 0 of 414 quiet days. Round starts: 8 of 15 on the day, 10 of 15 within a day. The patterns were
  tuned on the first 254 quiet days; the 160 held-out quiet days also gave 0 false alarms.
- Market contracts (all days since Oct 2023, ~320 contracts): fired on 9 days, all within a day of a verified
  strike day (0 false alarms); 6 of 15 round starts.
- Both together (what the two-signal rule needs when reports and airspace notices are silent): 8 of 131 strike
  days, 5 of 15 round starts (1 Oct 2024, 26 Oct 2024, 13 Jun 2025, 28 Feb 2026, 30 Aug 2026), 0 false alarms.
  The check finds the large rounds and misses most small ones (Iranian drone strikes in Iraqi Kurdistan, short
  US strikes on the coast), which the outlets rarely headline and no market covers. Field reports and airspace
  notices should catch some of those, but that is untested.

## Forecast days

The forecast is made on **quiet days** (no qualifying strike in the 7 days up to and including the day). Labels
for day *t*: a round starts on day *t*+1 … *t*+*h* (*h* = 1, 7, 30). While a round is under way (`state:
"active"`), the page still shows the figures with a note that they describe a new round after a quiet week.

## Inputs

All free, with long public histories, read as of **12:00 UTC** on day *t* using only what was public then:

| Input (name on the page) | Source | Daily value used |
|---|---|---|
| market odds | Polymarket contracts on strikes between Iran and Israel / the US, both directions, and US/Israel ceasefire contracts (gamma API search, data-api price history; ~320 contracts) | Price at 12:00 UTC. Per direction, contracts are turned into a chance of a strike within 1 / 7 / 30 days by interpolating between deadlines (constant hazard, monotone fit, as in `src/odds_history.py`); directions are combined as 1 − Π(1 − p). |
| change in market odds | same | change of the 30-day market chance over 7 days (log-odds) |
| news coverage volume | GDELT 2.0 DOC API, `timelinevolraw`, query `iran (strike OR attack OR missile OR airstrike OR war)` | share of all monitored articles, mean of the 7 days to yesterday (log); the 3-day share against its 60-day normal; and yesterday's share against the 30 days before it (z-score, added Dec 2026) |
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
3. **Blend** (changed Dec 2026), in three steps, each fitted only on earlier rounds' out-of-sample scores:
   - a weighted average of model and quoted market odds on the log-odds scale; the weight is the one with the best
     log loss on earlier rounds, shrunk halfway to equal weights (now 0.6 model at 24 h, 0.7 at 7 days);
   - half of the result is replaced by an isotonic recalibration (smoothed: one point per step, joined by
     straight lines), which lifts the figure where past figures ran low;
   - **floor**: when the market odds rose sharply in 3 days (log-odds +1.0 or more) and stand at 20% or more,
     the shown figure is never below them.

The published method per horizon is chosen from the walk-forward backtest: the blend when it beats both, or comes
within 5% of the better one's log loss while beating the other (3% before Dec 2026; the recalibrated 7-day blend
came out 3.1% behind the model alone, while giving far higher figures before the largest rounds); otherwise the
better of model and market. The market carries warnings about large, rare events the model's short history cannot
learn. Longer horizons are never shown lower than shorter ones.

**Range**: 10th–90th percentile over 100 bootstrap refits that resample whole rounds, with the same blend steps.
When the published figure is market odds as quoted (currently 30 days), the range is the spread between the
market and the blend. Ranges are wide (today 31–69% at 7 days): the model's coverage inputs are uncertain.

**Drivers**: each input's push on the 7-day log-odds against the long-run average (coefficient × standardised
value, weighted as in the published method). Related inputs are reported as one (news coverage: level, jump and
30-day z-score; news tone: level and change); the three largest are shown with their direction.

## Backtest (walk-forward)

Each round from the 4th onward is predicted by a model fitted only on days whose outcome was known before the
period around that round began (periods are split halfway between rounds). 12 rounds were tested, from 13 Oct 2024
to 17 Dec 2026, about 550 quiet days per horizon. Lower is better.

| Horizon | Published method | Brier: published / market / base rate | Log loss: published / market / base rate | Model alone (Brier / log loss) |
|---|---|---|---|---|
| 24 h | blend | 0.0209 / 0.0214 / 0.0213 | 0.096 / 0.103 / 0.107 | 0.0210 / 0.099 |
| 7 d | blend | 0.0951 / 0.1047 / 0.1139 | 0.314 / 0.361 / 0.395 | 0.0930 / 0.304 |
| 30 d | market as quoted | 0.1393 / 0.1393 / 0.1945 | 0.434 / 0.434 / 0.581 | 0.2089 / 0.622 |

Before the Dec 2026 changes the published figures scored 0.0210 / 0.098 (24 h), 0.0976 / 0.319 (7 d) and
0.1393 / 0.434 (30 d). Each change was kept only if it improved the walk-forward scores or raised the figures before
the largest rounds without hurting the scores much:

| Change (7-day Brier / log loss of the blend) | Result |
|---|---|
| baseline (equal-weight blend) | 0.0976 / 0.319 |
| + market momentum (3-day change) as an input | 0.0976 / 0.319: no gain, not kept as an input (used by the floor) |
| + momentum and acceleration | 0.0982 / 0.322: worse, dropped |
| + news coverage z-score against 30 days | 0.0968 / 0.315: kept |
| + blend weight from earlier rounds | 0.0967 / 0.316, much higher figures before 28 Feb 2026: kept |
| + isotonic recalibration (half) | 0.0944 / 0.313: kept (smoothed in production: 0.0951 / 0.314) |
| + floor at sharply rising market odds | 0.0943 / 0.312, higher figures before 13 Jun 2025 and 28 Feb 2026: kept |

7-day figure before the largest rounds (published, before → after the changes; market alone in brackets):

| Round | 7 days before | 3 days before | 1 day before |
|---|---|---|---|
| 26 Oct 2024 | 23% → 23% (48%) | 21% → 21% (45%) | 22% → 22% (50%) |
| 13 Jun 2025 | 6% → 7% (7%) | 8% → 8% (10%) | 14% → 30% (30%) |
| 28 Feb 2026 | 37% → 83% (83%) | 15% → 37% (31%) | 13% → 26% (24%) |

Honest reading:

- With 12 tested rounds the differences are within noise. Treat the scores as a sanity check, not proof.
- 24 hours: only 12 positive days. Everything is close to the base rate.
- 7 days: the blend beats the market and the base rate. The model alone still scores best (0.304), but its own
  figure stayed at 5–9% before the three largest rounds; the blend is published for that reason.
- The ranking of days got worse while calibration improved: the 7-day AUC fell from 0.86 to 0.80.
- 26 Oct 2024 is still missed: the market was high (48%) but steady, so the floor did not apply.
- 30 days: the model is worse than the base rate (the 2024–25 pattern, high coverage followed by a long lull,
  reversed in 2026). The blend improved (0.497 → 0.485 log loss) but market odds as quoted are still best and are
  published.
- Calibration (7 days, published): figures of 15–30% were followed by a round 45% of the time (still too low);
  30–50% by 31% (now a little too high); under 5% by 4%.
- The changes and the published method were chosen on the same backtest they are scored on (optimism).

Per-event lead-up (7-day figure, published blend, market alone in brackets) is in `data/forecast_model.json`
(`event_leads_7d`) and on the page under About → How accurate is the escalation forecast?

## Operations

- `.github/workflows/broadcast.yml`, `mode=full` (hourly): `python src/forecast.py --auto` refreshes the last
  21 days of inputs (open Polymarket contracts, one GDELT window, Brent), refits when the model is more than
  7 days old, and writes `data/forecast.json`. Other modes run `--carry` (publish the last forecast unchanged).
  The inputs, model and forecast are published with the page, and the next run continues from the published copy.
  The same step runs the hourly strike-day check (`data/events_auto.json`).
  Expected run time 30–70 s (GDELT answers slowly and limits callers to one request every 5 seconds; it is given
  50 s and the last reading is kept if it does not answer).
- Rebuild the inputs from scratch: `python src/forecast_data.py` (several minutes).
- Refit and backtest locally: `python src/forecast.py --train --offline` (about 10 s).
- **Verify new strike days now and then.** The hourly check keeps the state current, but the weekly refit learns
  only from `data/forecast_events.csv`. Add verified strike days there (with a source, using `events_auto.json` as
  a to-do list) and move `complete_through` forward.

## Wording

The page calls it a statistical estimate, uses neutral input names (market odds, news coverage volume, news tone,
oil price, airspace notices) and no alarm colours. The events file uses neutral direction labels.
