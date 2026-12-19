"""Three-day outlook for the index, with an honest walk-forward backtest.

Model: ridge regression on the index's own level and momentum, how the seven
components moved, how spread out they are, and the market's 5-day return.
It predicts the change in the index three trading days ahead. The forecast
is turned into probabilities for "up", "flat" (within +/-FLAT points) and
"down", and then into continue / hold / reverse relative to the current trend.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

HORIZON = 3
FLAT = 3.0          # index points counted as "standing still"
MIN_TRAIN = 300
REFIT_EVERY = 21
ALPHA = 5.0


def features(composite: pd.Series, scores: pd.DataFrame, bench: pd.Series) -> pd.DataFrame:
    s = composite
    sc = scores.reindex(s.index)
    f = pd.DataFrame(index=s.index)
    f["level"] = s - 50
    f["level_sq"] = (s - 50).abs() * np.sign(s - 50) * (s - 50).abs() / 50
    f["d1"] = s.diff(1)
    f["d3"] = s.diff(3)
    f["d5"] = s.diff(5)
    f["d10"] = s.diff(10)
    f["comp_d3"] = sc.diff(3).mean(axis=1)
    f["dispersion"] = sc.std(axis=1)
    f["ret5"] = bench.reindex(s.index).pct_change(5) * 100
    return f


def _fit(X, y, alpha=ALPHA):
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1
    Z = (X - mu) / sd
    Z1 = np.column_stack([np.ones(len(Z)), Z])
    reg = alpha * np.eye(Z1.shape[1])
    reg[0, 0] = 0
    beta = np.linalg.solve(Z1.T @ Z1 + reg, Z1.T @ y)
    resid = y - Z1 @ beta
    return dict(mu=mu, sd=sd, beta=beta, sigma=float(np.std(resid, ddof=Z1.shape[1])))


def _predict(m, X):
    Z = (X - m["mu"]) / m["sd"]
    return m["beta"][0] + Z @ m["beta"][1:]


def _probs(pred, sigma):
    p_up = 1 - norm.cdf(FLAT, loc=pred, scale=sigma)
    p_down = norm.cdf(-FLAT, loc=pred, scale=sigma)
    return p_up, 1 - p_up - p_down, p_down


def _round_sum1(d, rest):
    """Round to 3 decimals and let one entry absorb the rounding so they add up to exactly 1."""
    out = {k: round(float(v), 3) for k, v in d.items()}
    out[rest] = round(1 - sum(v for k, v in out.items() if k != rest), 3)
    return out


def _cls(v):
    return np.where(v > FLAT, 1, np.where(v < -FLAT, -1, 0))


def run(composite: pd.Series, scores: pd.DataFrame, bench: pd.Series) -> dict:
    f = features(composite, scores, bench)
    y = composite.shift(-HORIZON) - composite
    data = f.join(y.rename("y"))
    train_rows = data.dropna()
    cols = list(f.columns)

    # walk-forward backtest
    preds, actual, base_persist = [], [], []
    idx = train_rows.index
    if len(idx) > MIN_TRAIN + 50:
        for start in range(MIN_TRAIN, len(idx), REFIT_EVERY):
            # train only on rows whose target was known before 'start'
            tr = train_rows.iloc[:max(start - HORIZON, 50)]
            m = _fit(tr[cols].to_numpy(), tr["y"].to_numpy())
            te = train_rows.iloc[start:start + REFIT_EVERY]
            p = _predict(m, te[cols].to_numpy())
            for pi, (ts, row) in zip(p, te.iterrows()):
                pu, pf, pd_ = _probs(pi, m["sigma"])
                preds.append(int(np.argmax([pd_, pf, pu]) - 1))
                actual.append(int(_cls(np.array([row["y"]]))[0]))
                base_persist.append(int(_cls(np.array([row["d3"]]))[0]))
    preds, actual, base_persist = map(np.array, (preds, actual, base_persist))
    n = len(actual)
    backtest = None
    if n:
        last = slice(max(0, n - 500), n)
        backtest = dict(
            n=int(n),
            accuracy=round(float((preds == actual).mean()), 3),
            accuracy_recent=round(float((preds[last] == actual[last]).mean()), 3),
            baseline_flat=round(float((actual == 0).mean()), 3),
            baseline_persistence=round(float((base_persist == actual).mean()), 3),
            class_share={"down": round(float((actual == -1).mean()), 3),
                         "flat": round(float((actual == 0).mean()), 3),
                         "up": round(float((actual == 1).mean()), 3)},
        )

    # live forecast from a model trained on everything known today
    m = _fit(train_rows[cols].to_numpy(), train_rows["y"].to_numpy())
    x_now = f.dropna().iloc[-1]
    pred = float(_predict(m, x_now[cols].to_numpy()[None, :])[0])
    p_up, p_flat, p_down = _probs(pred, m["sigma"])
    now = float(composite.iloc[-1])

    d3 = float(x_now["d3"]); d5 = float(x_now["d5"])
    trend = 1 if (d3 if abs(d3) >= 1 else d5) > 0 else -1
    if abs(d3) < 1 and abs(d5) < 1.5:
        trend = 0
    if trend == 0:
        p_cont, p_rev = max(p_up, p_down), min(p_up, p_down)
    elif trend > 0:
        p_cont, p_rev = p_up, p_down
    else:
        p_cont, p_rev = p_down, p_up
    probs = {"continue": p_cont, "hold": p_flat, "reverse": p_rev}
    call = max(probs, key=probs.get)

    # explain: per-feature contribution in index points
    z = (x_now[cols].to_numpy() - m["mu"]) / m["sd"]
    contrib = {c: round(float(b * zz), 2) for c, b, zz in zip(cols, m["beta"][1:], z)}

    skill = None
    if backtest:
        best_base = max(backtest["baseline_flat"], backtest["baseline_persistence"])
        skill = round(backtest["accuracy"] - best_base, 3)
    top_prob = max(probs.values())
    confidence = "low"
    if skill is not None and skill > 0.02 and top_prob > 0.5:
        confidence = "high" if top_prob > 0.65 else "medium"

    lo, hi = pred - 1.2816 * m["sigma"], pred + 1.2816 * m["sigma"]
    return dict(
        horizon_days=HORIZON,
        flat_band=FLAT,
        current=round(now, 1),
        trend=trend,
        expected=round(float(np.clip(now + pred, 0, 100)), 1),
        expected_change=round(pred, 1),
        range80=[round(float(np.clip(now + lo, 0, 100)), 1), round(float(np.clip(now + hi, 0, 100)), 1)],
        probs=_round_sum1(probs, "hold"),
        probs_abs=_round_sum1({"up": p_up, "flat": p_flat, "down": p_down}, "flat"),
        call=call,
        confidence=confidence,
        skill_vs_baseline=skill,
        drivers=contrib,
        backtest=backtest,
    )
