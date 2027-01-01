"""Escalation forecast: the chance that a new round of strikes starts within 24 hours, 7 days and 30 days.

An escalation event is the first day of strikes on Iranian territory by a state, or by Iran on another state,
after at least 7 days with none (data/forecast_events.csv, docs/FORECAST.md). The forecast is made on
quiet days: days with no such strike in the 7 days up to and including today.

Inputs (src/forecast_data.py, data/forecast_features.json), all public before the moment of the forecast:
  market odds (Polymarket), news coverage volume and news tone (GDELT), oil price (Brent).
Model, per horizon: L2-regularised logistic regression on standardised inputs, calibrated with Platt scaling
on out-of-fold scores, blended with the quoted market odds (weight and isotonic recalibration fitted on earlier
rounds only; never below sharply rising market odds) when that blend did well in the backtest.
The backtest is walk-forward: each past event is predicted only from data that ended before it.
State ("quiet" / "active"): the verified list (data/forecast_events.csv), then the days found by the hourly
strike-day check (src/escalation_detect.py, data/events_auto.json). Training uses the verified list only.

Usage:
  python src/forecast.py --train     refresh inputs, backtest, fit, write data/forecast_model.json, then forecast
  python src/forecast.py             refresh inputs and write data/forecast.json with the stored model
  python src/forecast.py --auto      as above, retraining first when the model is older than 7 days
  python src/forecast.py --carry     no network beyond the published copies: keep the published forecast
  add --offline to skip the input refresh and the strike-day check (use data/forecast_features.json as it is)

Output: data/forecast.json
  {"generated", "state": "quiet"|"active"|"unknown", "horizons": {"24h"|"7d"|"30d": {"p", "low", "high", "method"}},
   "top_drivers": [{"id", "dir": "up"|"down", "value"}], "inputs": {...}, "backtest": {...}, "live_inputs": {...}}
"""
import csv
import json
import math
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import requests
from sklearn.linear_model import LogisticRegression

try:  # scikit-learn 1.10 renamed C (inverse strength) to alpha (strength)
    _ALPHA = 'alpha' in LogisticRegression().get_params()
except Exception:
    _ALPHA = False

sys.path.insert(0, str(Path(__file__).resolve().parent))

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
FEATURES = DATA / "forecast_features.json"
EVENTS = DATA / "forecast_events.csv"
MODEL = DATA / "forecast_model.json"
OUT = DATA / "forecast.json"
SITE = "https://airsolitude.github.io/quiet-lantern/data/"
UA = {"User-Agent": "quiet-lantern/1.0 (+https://github.com/airsolitude/quiet-lantern)"}

HORIZONS = {"24h": 1, "7d": 7, "30d": 30}
QUIET_DAYS = 7          # a new round needs this many days without strikes before it
TRAIN_FROM = "2024-01-01"
C_MODEL = 0.1           # strong L2: few events, keep coefficients small
C_PLATT = 10.0
MIN_TRAIN_EVENTS = 3    # walk-forward starts once this many events are behind
N_BOOT = 100
# Neutral names, as shown on the page
FEATURES_USED = ["market", "market_missing", "market_change", "coverage", "coverage_jump", "tone", "tone_change", "oil_change",
                 "coverage_z30"]
LABELS = {
    "market": ("market odds", "احتمال بازار پیش‌بینی"),
    "market_missing": ("no market odds", "نبود احتمال بازار"),
    "market_change": ("change in market odds over 7 days", "تغییر احتمال بازار در ۷ روز"),
    "coverage": ("news coverage volume", "حجم پوشش خبری"),
    "coverage_jump": ("news coverage volume against its recent normal", "حجم پوشش خبری نسبت به روال اخیر"),
    "tone": ("news tone", "لحن اخبار"),
    "tone_change": ("change in news tone", "تغییر لحن اخبار"),
    "oil_change": ("oil price", "قیمت نفت"),
    "coverage_z30": ("news coverage volume against the last 30 days", "حجم پوشش خبری نسبت به ۳۰ روز گذشته"),
}
# Post-processing of the blend, each kept because it improved the walk-forward scores (docs/FORECAST.md):
# the model's weight is chosen on earlier rounds' out-of-sample scores, shrunk halfway to equal weights;
# half of the estimate is replaced by an isotonic recalibration fitted on those scores; and when the market
# odds jumped sharply in 3 days (log-odds +1.0 or more, odds at least 20%), the estimate is never below them.
FLOOR_MOM, FLOOR_MIN = 1.0, 0.2
P_MIN, P_MAX = 0.001, 0.999  # published range; never exactly 0 or 1
ISO_MIX = 0.5
MIN_HIST_DAYS, MIN_HIST_EVENTS = 200, 3
# Shown for context only, never used to train: their history starts in Dec 2026
LIVE_ONLY = ["airspace notices", "field report counts", "civilian flight counts"]


# ---------------------------------------------------------------- data

AUTO = DATA / "events_auto.json"


def load_auto():
    try:
        return json.loads(AUTO.read_text())
    except Exception:
        return None


def load_state_events():
    """Strike days for today's state: the verified list, then the detector's days after it
    (src/escalation_detect.py). Watched-through date: the later of the two."""
    days, starts, complete = load_events()
    auto = load_auto()
    if not auto:
        return days, starts, complete, []
    extra = [d["date"] for d in auto.get("days") or [] if d["date"] > complete]
    allk = sorted(set(days) | set(extra))
    for d in extra:
        t = date.fromisoformat(d)
        if not any((t - timedelta(days=k)).isoformat() in allk for k in range(1, QUIET_DAYS + 1)):
            starts.append(d)
    ct = auto.get("checked_through") or ""
    return allk, sorted(set(starts)), max(complete, ct), extra


def load_events():
    """The verified list (data/forecast_events.csv). Training uses only this list: the detector misses many
    small rounds, and a missed round would be learned as a quiet day."""
    days, starts, complete = [], [], None
    with open(EVENTS, encoding="utf-8") as f:
        lines = f.read().splitlines()
    for line in lines:
        if line.startswith("# complete_through:"):
            complete = line.split(":", 1)[1].strip()
    for r in csv.DictReader([l for l in lines if not l.startswith("#")]):
        days.append(r["date"])
        if r["round_start"] == "1":
            starts.append(r["date"])
    return sorted(set(days)), sorted(starts), complete


def _logit(p):
    p = min(max(p, 0.005), 0.995)
    return math.log(p / (1 - p))


def _sig(x):
    return 1 / (1 + math.exp(-max(min(x, 30), -30)))


def _mean(xs):
    xs = [x for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return sum(xs) / len(xs) if xs else None


def build_matrix(rows, now_row=None):
    """Feature rows for every day. Values read at 12:00 UTC on day t use market prices at that moment,
    news up to the end of day t-1 and the oil price of day t-7 (the published series runs days behind)."""
    idx = {r["d"]: i for i, r in enumerate(rows)}
    n = len(rows)
    out = {}
    cov = [r.get("cov") for r in rows]
    tone = [r.get("tone") for r in rows]
    oil = [r.get("oil") for r in rows]

    def last_oil(i):
        for j in range(i, max(-1, i - 10), -1):
            if j >= 0 and oil[j] is not None:
                return oil[j]
        return None

    for i, r in enumerate(rows):
        f = {}
        mk = {h: r.get(f"mkt{h}") for h in (1, 7, 30)}
        if now_row is not None and i == n - 1:
            mk = {h: now_row.get(f"mkt{h}", mk[h]) for h in (1, 7, 30)}
        for h in (1, 7, 30):
            f[f"lm{h}"] = None if mk[h] is None else _logit(mk[h])
            f[f"m{h}"] = mk[h]
        prev = rows[i - 7].get("mkt30") if i >= 7 else None
        f["market_change"] = None if (mk[30] is None or prev is None) else _logit(mk[30]) - _logit(prev)
        c7 = _mean(cov[max(0, i - 7):i])
        c3 = _mean(cov[max(0, i - 3):i])
        base = [math.log(c) for c in cov[max(0, i - 60):max(0, i - 7)] if c]
        f["coverage"] = math.log(c7 + 1e-5) if c7 else None
        if c3 and len(base) >= 20:
            sd = float(np.std(base)) or 1.0
            f["coverage_jump"] = (math.log(c3) - float(np.mean(base))) / sd
        else:
            f["coverage_jump"] = None
        t3 = _mean(tone[max(0, i - 3):i])
        t30 = _mean(tone[max(0, i - 30):max(0, i - 3)])
        f["tone"] = t3
        f["tone_change"] = None if (t3 is None or t30 is None) else t3 - t30
        # Momentum of the market odds: change in log-odds over 3 days (used by the floor rule)
        for h in (1, 7, 30):
            p3 = rows[i - 3].get(f"mkt{h}") if i >= 3 else None
            f[f"mom{h}"] = None if (mk[h] is None or p3 is None) else _logit(mk[h]) - _logit(p3)
        # Yesterday's coverage against the 30 days before it (z-score of the log share)
        b30 = [math.log(c) for c in cov[max(0, i - 31):max(0, i - 1)] if c]
        c1 = cov[i - 1] if i >= 1 else None
        f["coverage_z30"] = ((math.log(c1) - float(np.mean(b30))) / (float(np.std(b30)) or 1.0)) if (c1 and len(b30) >= 15) else None
        o1, o2 = last_oil(i - 7) if i >= 7 else None, last_oil(i - 21) if i >= 21 else None
        f["oil_change"] = math.log(o1 / o2) if (o1 and o2) else None
        out[r["d"]] = f
    return out


def vector(f, h):
    """Inputs for horizon h (days). Missing values stay NaN here and are filled with the training mean later."""
    lm = f.get(f"lm{h}")
    v = [lm, 1.0 if lm is None else 0.0, f["market_change"], f["coverage"], f["coverage_jump"], f["tone"],
         f["tone_change"], f["oil_change"], f.get("coverage_z30")]
    return [np.nan if x is None else float(x) for x in v]


def dataset(feats, strike_days, starts, complete, h):
    strike = set(strike_days)
    st = sorted(date.fromisoformat(s) for s in starts)
    end = date.fromisoformat(complete)
    rows = []
    for d, f in sorted(feats.items()):
        t = date.fromisoformat(d)
        if d < TRAIN_FROM or t + timedelta(days=h) > end:
            continue
        if any((t - timedelta(days=k)).isoformat() in strike for k in range(QUIET_DAYS)):
            continue  # not a quiet day: a round is under way
        y = int(any(t < s <= t + timedelta(days=h) for s in st))
        rows.append((d, vector(f, h), y, f.get(f"m{h}"), f.get(f"mom{h}")))
    return rows


# ---------------------------------------------------------------- model

class Scaler:
    def fit(self, X):
        self.mu = np.nanmean(X, axis=0)
        self.mu = np.where(np.isnan(self.mu), 0.0, self.mu)
        Xf = np.where(np.isnan(X), self.mu, X)
        self.sd = Xf.std(axis=0)
        self.sd = np.where(self.sd < 1e-9, 1.0, self.sd)
        return self

    def __call__(self, X):
        X = np.where(np.isnan(X), self.mu, X)
        return (X - self.mu) / self.sd


def _fit_lr(Z, y, C):
    if len(set(y)) < 2:
        return None
    m = LogisticRegression(alpha=1.0 / C, max_iter=2000) if _ALPHA else LogisticRegression(C=C, max_iter=2000)
    m.fit(Z, y)
    return m


def _blocks(days, n=5):
    """Contiguous time blocks of the training days (for out-of-fold calibration scores)."""
    k = len(days)
    return [list(range(i * k // n, (i + 1) * k // n)) for i in range(n)]


class Model:
    """Logistic regression + Platt scaling; and a Platt-calibrated market-only model."""

    def fit(self, X, y, mk, days):
        y = np.asarray(y)
        self.base = float(y.mean())
        self.sc = Scaler().fit(X)
        Z = self.sc(X)
        self.lr = _fit_lr(Z, y, C_MODEL)
        # Out-of-fold scores for calibration
        oof = np.full(len(y), np.nan)
        for blk in _blocks(days):
            tr = np.setdiff1d(np.arange(len(y)), blk)
            sc = Scaler().fit(X[tr])
            m = _fit_lr(sc(X[tr]), y[tr], C_MODEL)
            if m is not None:
                oof[blk] = m.decision_function(sc(X[blk]))
        ok = ~np.isnan(oof)
        self.platt = _fit_lr(oof[ok].reshape(-1, 1), y[ok], C_PLATT) if ok.sum() > 20 else None
        # Market odds, calibrated: logit of the market price (or a flag when there is none)
        M = self._mk(mk)
        self.mcal = _fit_lr(M, y, C_PLATT)
        return self

    @staticmethod
    def _mk(mk):
        return np.array([[0.0, 1.0] if m is None else [_logit(m), 0.0] for m in mk])

    def score(self, X):
        return self.lr.decision_function(self.sc(X)) if self.lr is not None else np.full(len(X), _logit(self.base))

    def p_model(self, X):
        s = self.score(X)
        if self.platt is not None:
            return self.platt.predict_proba(s.reshape(-1, 1))[:, 1]
        return 1 / (1 + np.exp(-s))

    def p_market_cal(self, mk):
        if self.mcal is None:
            return np.full(len(mk), self.base)
        return self.mcal.predict_proba(self._mk(mk))[:, 1]

    def p_market_raw(self, mk):
        return np.array([self.base if m is None else min(max(m, 0.001), 0.999) for m in mk])

    def p_blend(self, X, mk):
        # Equal weights on the log-odds scale; the market enters as quoted (recalibrating it on past
        # regimes flattened its warnings before the largest events)
        a, b = self.p_model(X), self.p_market_raw(mk)
        la, lb = np.log(a / (1 - a)), np.log(b / (1 - b))
        return 1 / (1 + np.exp(-(0.5 * la + 0.5 * lb)))

    def predict(self, X, mk):
        return {"base": np.full(len(X), self.base), "market": self.p_market_raw(mk),
                "market_cal": self.p_market_cal(mk), "model": self.p_model(X), "blend_eq": self.p_blend(X, mk)}


def _lg(p):
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


def fit_post(pm, mr, y):
    """Blend weight and isotonic map from out-of-sample scores of earlier rounds. None until there are enough."""
    pm, mr, y = np.asarray(pm, float), np.asarray(mr, float), np.asarray(y, float)
    if len(y) < MIN_HIST_DAYS or y.sum() < MIN_HIST_EVENTS:
        return None
    best = None
    for w in np.linspace(0, 1, 11):
        ll = metrics(1 / (1 + np.exp(-(w * _lg(pm) + (1 - w) * _lg(mr)))), y)["logloss"]
        if best is None or ll < best[0]:
            best = (ll, float(w))
    from sklearn.isotonic import IsotonicRegression
    eq = 1 / (1 + np.exp(-(0.5 * _lg(pm) + 0.5 * _lg(mr))))
    ir = IsotonicRegression(y_min=0.005, y_max=0.95, out_of_bounds="clip").fit(eq, y)
    # Smoothed: one point per flat step of the isotonic fit, at the step's mean score, joined by straight lines
    xs, ys = np.asarray(ir.X_thresholds_), np.asarray(ir.y_thresholds_)
    px, py = [], []
    for v in np.unique(ys):
        sel = ys == v
        px.append(float(xs[sel].mean()))
        py.append(float(v))
    order = np.argsort(px)
    px, py = list(np.array(px)[order]), list(np.array(py)[order])
    return {"w": round(0.5 * best[1] + 0.25, 3), "iso_x": _r(px, 4), "iso_y": _r(py, 4)}


def post_blend(pm, mr, post, mk=None, mom=None):
    """The published blend: weighted log-odds blend, isotonic mix, then the floor at sharply rising market odds."""
    w = post["w"] if post else 0.5
    p = 1 / (1 + np.exp(-(w * _lg(pm) + (1 - w) * _lg(mr))))
    if post and post.get("iso_x"):
        p = (1 - ISO_MIX) * p + ISO_MIX * np.interp(p, post["iso_x"], post["iso_y"])
    if mk is not None and mom is not None:
        p = np.array([max(pi, m) if (m is not None and mo is not None and mo >= FLOOR_MOM and m >= FLOOR_MIN) else pi
                      for pi, m, mo in zip(p, mk, mom)])
    return p


METHODS = ["base", "market", "market_cal", "model", "blend_eq", "blend"]


def metrics(p, y):
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    y = np.asarray(y, float)
    brier = float(np.mean((p - y) ** 2))
    ll = float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
    # Calibration: 5 bins by predicted value
    bins = []
    edges = [0, 0.05, 0.15, 0.3, 0.5, 1.01]
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & (p < hi)
        if m.sum():
            bins.append({"bin": f"{lo:.2f}-{min(hi, 1):.2f}", "n": int(m.sum()), "pred": round(float(p[m].mean()), 3),
                         "obs": round(float(y[m].mean()), 3)})
    # AUC (rank)
    pos, neg = p[y == 1], p[y == 0]
    auc = None
    if len(pos) and len(neg):
        auc = float(((pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()) / (len(pos) * len(neg)))
    return {"brier": round(brier, 4), "logloss": round(ll, 4), "auc": None if auc is None else round(auc, 3), "calibration": bins}


def backtest(feats, strike_days, starts, complete):
    """Walk-forward: the period around each event is predicted by a model fitted only on days whose outcome was
    known before that period began. The first MIN_TRAIN_EVENTS events only train."""
    st = sorted(starts)
    sd = [date.fromisoformat(s) for s in st]
    mids = [sd[0] - timedelta(days=10_000)] + [sd[i - 1] + (sd[i] - sd[i - 1]) / 2 for i in range(1, len(sd))] + \
           [date(2100, 1, 1)]
    res = {}
    preds7 = {}
    oof = {}
    for name, h in HORIZONS.items():
        data = dataset(feats, strike_days, starts, complete, h)
        days = [r[0] for r in data]
        X = np.array([r[1] for r in data])
        y = np.array([r[2] for r in data])
        mk = [r[3] for r in data]
        mom = [r[4] for r in data]
        pooled = {m: [] for m in METHODS}
        ys, fold_days = [], []
        hist_pm, hist_mr = [], []  # out-of-sample scores of earlier rounds, for the blend weight and isotonic map
        for k in range(MIN_TRAIN_EVENTS, len(sd)):
            lo, hi = mids[k], mids[k + 1]
            te = [i for i, d in enumerate(days) if lo <= date.fromisoformat(d) < hi]
            tr = [i for i, d in enumerate(days) if date.fromisoformat(d) + timedelta(days=h) < lo]
            if not te or y[tr].sum() < 2:
                continue
            m = Model().fit(X[tr], y[tr], [mk[i] for i in tr], [days[i] for i in tr])
            P = m.predict(X[te], [mk[i] for i in te])
            post = fit_post(hist_pm, hist_mr, ys)
            P["blend"] = post_blend(P["model"], P["market"], post, [mk[i] for i in te], [mom[i] for i in te])
            for meth in METHODS:
                pooled[meth] += list(P[meth])
            hist_pm += list(P["model"])
            hist_mr += list(P["market"])
            ys += list(y[te])
            fold_days += [days[i] for i in te]
            if h == 7:
                # Lead-up to the event: the 7-day probability 1, 3 and 7 days before, from this fold's model
                allf = {d: vector(feats[d], 7) for d in feats}
                ev = sd[k]
                for lead in (1, 3, 7):
                    d = (ev - timedelta(days=lead)).isoformat()
                    if d in allf:
                        Xi = np.array([allf[d]])
                        mi = [feats[d].get("m7")]
                        Pi = m.predict(Xi, mi)
                        Pi["blend"] = post_blend(Pi["model"], Pi["market"], post, mi, [feats[d].get("mom7")])
                        preds7.setdefault(st[k], {})[lead] = {meth: round(float(Pi[meth][0]), 3) for meth in METHODS}
        res[name] = {"n_days": len(ys), "n_positive_days": int(sum(ys)),
                     "events_tested": sum(1 for k in range(MIN_TRAIN_EVENTS, len(sd))
                                          if any(mids[k] <= date.fromisoformat(d) < mids[k + 1] for d in fold_days)),
                     "from": fold_days[0] if fold_days else None,
                     "methods": {meth: metrics(pooled[meth], ys) for meth in METHODS} if ys else {}}
        oof[name] = (hist_pm, hist_mr, ys)
        if name == "24h":
            res[name]["note"] = "24-hour outcomes are rare (one positive day per event), so these scores are noisy."
    return res, preds7, oof


BLEND_TOLERANCE = 1.05


def choose(bt):
    """Per horizon, from the walk-forward log loss: the blend of model and market when it beats both, or comes
    within 5% of the better one while beating the other (3% until Dec 2026; the recalibrated blend came out 3.1%
    behind the model alone at 7 days, while giving far higher odds before the largest rounds). Near-ties go to the blend on purpose: the market carries
    warnings about large, rare events that the model's short history cannot learn. Otherwise the better one."""
    out = {}
    for name, r in bt.items():
        ms = r.get("methods") or {}
        if not ms:
            out[name] = "market"
            continue
        ll = {k: ms[k]["logloss"] for k in ("market", "market_cal", "model", "blend")}
        mkt = min(("market", "market_cal"), key=ll.get)
        best = min(ll["model"], ll[mkt])
        if ll["blend"] <= best * BLEND_TOLERANCE and ll["blend"] < max(ll["model"], ll[mkt]):
            out[name] = "blend"
        else:
            out[name] = min(("model", mkt), key=ll.get)
    return out


def train(feats, strike_days, starts, complete):
    bt, leads, oof = backtest(feats, strike_days, starts, complete)
    chosen = choose(bt)
    params = {}
    rng = np.random.default_rng(7)
    for name, h in HORIZONS.items():
        data = dataset(feats, strike_days, starts, complete, h)
        days = [r[0] for r in data]
        X = np.array([r[1] for r in data])
        y = np.array([r[2] for r in data])
        mk = [r[3] for r in data]
        m = Model().fit(X, y, mk, days)
        params[name] = {"h": h, **_export(m), "method": chosen[name], "n": len(y), "positives": int(y.sum()),
                        "post": fit_post(*oof[name])}
        # Bootstrap over rounds (blocks between events) for an uncertainty range
        st = sorted(date.fromisoformat(s) for s in starts)
        blk = np.array([sum(1 for s in st if s <= date.fromisoformat(d)) for d in days])
        ids = np.unique(blk)
        boots = []
        for _ in range(N_BOOT):
            pick = rng.choice(ids, size=len(ids), replace=True)
            idx = np.concatenate([np.where(blk == b)[0] for b in pick])
            if y[idx].sum() < 2 or y[idx].sum() == len(idx):
                continue
            try:
                mb = Model().fit(X[idx], y[idx], [mk[i] for i in idx], [days[i] for i in idx])
                boots.append(_export(mb))
            except Exception:
                continue
        params[name]["boot"] = boots
    model = {
        "trained_utc": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "label": "first day of strikes on Iranian territory by a state, or by Iran on another state, after at least "
                 f"{QUIET_DAYS} days with none; forecast made on quiet days",
        "events": starts, "events_complete_through": complete,
        "features": FEATURES_USED, "live_only_inputs_not_trained": LIVE_ONLY,
        "horizons": params, "backtest": bt, "event_leads_7d": leads,
    }
    MODEL.write_text(json.dumps(model, separators=(",", ":")))
    return model


def _r(a, n=5):
    return [round(float(x), n) for x in np.atleast_1d(a)]


def _export(m):
    d = {"base": round(m.base, 5), "mu": _r(m.sc.mu), "sd": _r(m.sc.sd)}
    d["coef"] = _r(m.lr.coef_[0]) if m.lr is not None else None
    d["icpt"] = round(float(m.lr.intercept_[0]), 5) if m.lr is not None else None
    d["platt"] = [round(float(m.platt.coef_[0][0]), 5), round(float(m.platt.intercept_[0]), 5)] if m.platt is not None else None
    d["mcal"] = (_r(m.mcal.coef_[0]) + [round(float(m.mcal.intercept_[0]), 5)]) if m.mcal is not None else None
    return d


def _apply(p, x, m7, mom=None, post=None):
    """Probabilities from exported parameters for one input vector x (list, NaN for missing).
    post: the horizon's blend post-processing (the main model's, also used for the bootstrap copies)."""
    mu, sd = np.array(p["mu"]), np.array(p["sd"])
    xv = np.array(x, float)
    z = (np.where(np.isnan(xv), mu, xv) - mu) / sd
    s = float(np.dot(p["coef"], z) + p["icpt"]) if p.get("coef") else _logit(p["base"])
    pm = _sig(p["platt"][0] * s + p["platt"][1]) if p.get("platt") else _sig(s)
    if p.get("mcal"):
        a, b, c = p["mcal"]
        pc = _sig(a * (_logit(m7) if m7 is not None else 0.0) + b * (0.0 if m7 is not None else 1.0) + c)
    else:
        pc = p["base"]
    blend = _sig(0.5 * _logit(pm) + 0.5 * _logit(pc))
    raw = p["base"] if m7 is None else min(max(m7, 0.001), 0.999)
    post = post if post is not None else p.get("post")
    blend = float(post_blend(np.array([pm]), np.array([raw]), post, [m7], [mom])[0])
    return {"model": pm, "market_cal": pc, "market": raw, "blend": blend, "w": (post or {}).get("w", 0.5),
            "contrib": (np.array(p["coef"]) * z) if p.get("coef") else None}


# ---------------------------------------------------------------- forecast

def _published(name):
    try:
        r = requests.get(SITE + name, headers=UA, timeout=20)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


def live_inputs():
    """Context the model does not use yet (no history): today's airspace notices, field reports, flights."""
    out = {}
    try:
        b = json.loads((DATA / "brief.json").read_text())
        ind = b.get("indicators") or {}
        out["airspace_notices_24h"] = ind.get("notam24")
        out["field_reports_24h"] = ind.get("kinetic24")
    except Exception:
        pass
    try:
        fh = json.loads((DATA / "flight_history.json").read_text())
        hrs = fh.get("hours") or []
        out["flights_last_hour"] = hrs[-1][1] if hrs else None
    except Exception:
        pass
    return out


def _auto_summary():
    a = load_auto()
    if not a:
        return None
    return {"checked_through": a.get("checked_through"), "updated_utc": a.get("updated_utc"),
            "days": [{k: d.get(k) for k in ("date", "signals", "confidence", "round_start")} for d in (a.get("days") or [])[-5:]],
            "watch": a.get("watch") or [], "last_run": a.get("last_run")}


def detect(fdata):
    """Hourly strike-day check (mode=full). Fails soft: the published copy stays as it was."""
    try:
        import escalation_detect
        days, _, _ = load_events()
        out = escalation_detect.run(market_jump_list=fdata.get("jumps"), known_days=days)
        print("detector:", {k: v.get("fired") for k, v in (out.get("last_run") or {}).items() if isinstance(v, dict)},
              "checked through", out.get("checked_through"), "detected days", [d["date"] for d in out.get("days") or []][-3:])
    except Exception as e:
        print("detector failed:", type(e).__name__, e)


def forecast(model, fdata):
    rows = fdata["days"]
    now_row = fdata.get("now")
    feats = build_matrix(rows, now_row)
    today = rows[-1]["d"]
    f = feats[today]
    strike_days, starts, complete, auto_days = load_state_events()
    t = date.fromisoformat(today)
    recent = [d for d in strike_days if 0 <= (t - date.fromisoformat(d)).days < QUIET_DAYS]
    stale = (t - date.fromisoformat(complete)).days > 14
    state = "unknown" if stale else ("active" if recent else "quiet")

    hz, drivers = {}, {}
    for name, p in model["horizons"].items():
        h = p["h"]
        x = vector(f, h)
        m = f.get(f"m{h}")
        mom = f.get(f"mom{h}")
        r = _apply(p, x, m, mom)
        meth = p["method"]
        pv = r[meth]
        floor = m is not None and mom is not None and mom >= FLOOR_MOM and m >= FLOOR_MIN and pv < m
        if floor:  # market odds rising sharply: never show less than them
            pv = m
        # A statistical estimate is never certain: strike contracts trade near 1.0 while attacks are reported
        # (they resolve on them), so keep every published value inside [P_MIN, P_MAX]; the page shows
        # "over 99%" / "under 1%" at the ends.
        pv = min(max(pv, P_MIN), P_MAX)
        boots = [_apply(b, x, m, mom, p.get("post"))[meth] for b in p.get("boot") or [] if b.get("coef")]
        if meth in ("model", "blend") and len(boots) >= 20:
            lo, hi = float(np.percentile(boots, 10)), float(np.percentile(boots, 90))
        else:  # market odds as quoted: show the spread between the market and the blend instead
            lo, hi = min(r["market"], r["blend"]), max(r["market"], r["blend"])
        lo, hi = min(max(lo, P_MIN), P_MAX), min(max(hi, P_MIN), P_MAX)
        hz[name] = {"p": round(pv, 3), "low": round(min(lo, pv), 3), "high": round(max(hi, pv), 3), "method": meth,
                    "market": None if m is None else round(min(max(m, P_MIN), P_MAX), 3), "floor": bool(floor)}
        if r["contrib"] is not None and name == "7d":
            # Push of each input on the published 7-day estimate, in log-odds, against the long-run average
            a = p["platt"][0] if p.get("platt") else 1.0
            w = {"model": 1.0, "blend": r["w"]}.get(meth, 0.0)
            drivers = {FEATURES_USED[i]: w * a * float(c) for i, c in enumerate(r["contrib"])}
            if meth in ("blend", "market"):
                wm = (1 - r["w"]) if meth == "blend" else 1.0
                drivers["market"] = drivers.get("market", 0.0) + wm * (_logit(r["market"]) - _logit(p["base"]))
    # Longer horizons can never be less likely than shorter ones
    run_p = run_l = run_h = 0.0
    for name in ("24h", "7d", "30d"):
        run_p, run_l, run_h = max(run_p, hz[name]["p"]), max(run_l, hz[name]["low"]), max(run_h, hz[name]["high"])
        hz[name].update(p=run_p, low=run_l, high=run_h)
    # Drivers: inputs pushing the 7-day estimate furthest from the long-run average. Market missing and
    # market are reported as one input.
    # Related inputs are reported as one: news coverage (level, jump, 30-day z-score), tone (level, change),
    # market (odds, missing flag; the 7-day change stays separate)
    for k, into in (("market_missing", "market"), ("coverage_jump", "coverage"), ("coverage_z30", "coverage"),
                    ("tone_change", "tone")):
        if k in drivers:
            drivers[into] = drivers.get(into, 0) + drivers.pop(k)
    top = sorted(drivers.items(), key=lambda kv: -abs(kv[1]))[:3]
    vals = {"market": f.get("m7"), "market_change": f.get("market_change"), "coverage": f.get("coverage"),
            "coverage_z30": f.get("coverage_z30"),
            "coverage_jump": f.get("coverage_jump"), "tone": f.get("tone"), "tone_change": f.get("tone_change"),
            "oil_change": f.get("oil_change")}
    top_drivers = [{"id": k, "en": LABELS[k][0], "fa": LABELS[k][1], "dir": "up" if v > 0 else "down",
                    "weight": round(abs(v), 3), "value": None if vals.get(k) is None else round(vals[k], 4)}
                   for k, v in top if abs(v) >= 0.02]

    bt = model["backtest"]
    summary = {}
    for name, r in bt.items():
        ms = r.get("methods") or {}
        summary[name] = {"n_days": r["n_days"], "events_tested": r["events_tested"], "from": r.get("from"),
                         "method": model["horizons"][name]["method"],
                         **{k: {"brier": v["brier"], "logloss": v["logloss"], "auc": v["auc"]} for k, v in ms.items()}}
    out = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "as_of_day": today, "market_time": (now_row or {}).get("t"),
        "state": state, "last_strike_day": strike_days[-1] if strike_days else None,
        "events_complete_through": complete,
        "events_verified_through": load_events()[2],
        "events_auto": _auto_summary(),
        "horizons": hz, "top_drivers": top_drivers,
        "inputs": {k: (None if v is None else round(v, 4)) for k, v in vals.items()},
        "missing": [k for k in ("market", "coverage", "tone", "oil_change") if vals.get(k) is None],
        "model_trained": model["trained_utc"], "events": len(model["events"]),
        "backtest": summary, "event_leads_7d": model.get("event_leads_7d"),
        "calibration_7d": ((bt.get("7d") or {}).get("methods") or {}).get(model["horizons"]["7d"]["method"], {}).get("calibration"),
        "live_inputs": live_inputs(), "live_inputs_note": "shown for context; not used by the model until they have history",
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    return out


def main(argv):
    if "--carry" in argv:
        for name in ("forecast.json", "forecast_model.json", "forecast_features.json", "events_auto.json"):
            d = _published(name)
            if d:
                (DATA / name).write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        print("carried published forecast" if (DATA / "forecast.json").exists() else "no published forecast")
        return
    t0 = time.time()
    if "--offline" in argv:
        fdata = json.loads(FEATURES.read_text())
    else:
        import forecast_data
        fdata = forecast_data.run(update=True)
    print(f"inputs ready in {time.time() - t0:.0f}s: {len(fdata['days'])} days to {fdata['days'][-1]['d']}")
    model = None
    if "--train" not in argv:
        try:
            model = json.loads(MODEL.read_text())
        except Exception:
            model = None
        pub = _published("forecast_model.json")
        if pub and (not model or pub.get("trained_utc", "") > model.get("trained_utc", "")):
            model = pub
    retrain = "--train" in argv or model is None or model.get("features") != FEATURES_USED
    if "--auto" in argv and model:
        age = datetime.now(timezone.utc) - datetime.fromisoformat(model["trained_utc"])
        retrain = retrain or age > timedelta(days=7)
    if retrain:
        strike_days, starts, complete = load_events()
        model = train(build_matrix(fdata["days"]), strike_days, starts, complete)
        print(f"trained in {time.time() - t0:.0f}s")
    if "--offline" not in argv or "--detect" in argv:
        detect(fdata)
    out = forecast(model, fdata)
    print("forecast", {k: (v["p"], v["low"], v["high"], v["method"]) for k, v in out["horizons"].items()},
          "state", out["state"], "drivers", [d["id"] for d in out["top_drivers"]], f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main(sys.argv[1:])
