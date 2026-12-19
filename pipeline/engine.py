"""Turns raw market data into the seven components and the 0-100 index."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

from . import config as C


def rating(score: float) -> str:
    for lo, hi, name in C.BANDS:
        if lo <= score < hi:
            return name
    return "extreme_greed" if score >= 100 else "extreme_fear"


def first_available(close: pd.DataFrame, symbols):
    for s in symbols:
        if s in close and close[s].dropna().shape[0] > 300:
            return s, close[s].dropna()
    return None, None


def zscore_to_score(raw: pd.Series, window: int = C.ZSCORE_WINDOW) -> pd.Series:
    """Map a series to 0-100 by how unusual today's value is versus the past year."""
    mp = min(int(window * 0.8), 200)
    mu = raw.rolling(window, min_periods=mp).mean()
    sd = raw.rolling(window, min_periods=mp).std()
    z = ((raw - mu) / sd.replace(0, np.nan)).clip(-3.5, 3.5)
    return pd.Series(100 * norm.cdf(z), index=raw.index)


def resolve_basket(basket):
    """A basket is a list of symbols, or 'sp500' / 'sp500_nyse' for the full index list."""
    if isinstance(basket, (list, tuple)):
        return list(basket)
    import csv
    from pathlib import Path
    rows = list(csv.DictReader(open(Path(__file__).parent / "data" / "sp500.csv")))
    if basket == "sp500_nyse":
        rows = [r for r in rows if r["exchange"] == "NYSE"]
    return [r["symbol"] for r in rows]


def apply_overrides(market: dict, overrides: dict | None) -> dict:
    import copy
    m = copy.deepcopy(market)
    for k, v in (overrides or {}).items():
        if k == "safe_haven_symbols":
            m["safe_haven"]["symbols"] = v
        elif k != "window":
            m[k] = v
    return m


def symbols_for(market: dict) -> list[str]:
    b = market["benchmark"]
    syms = list(b.get("symbols", []))
    for alts in b.get("composite", {}).values():
        syms += alts
    syms += resolve_basket(market["basket"])
    v, o, s, j = market["volatility"], market["options"], market["safe_haven"], market["junk"]
    if v["kind"] == "implied":
        syms += v["symbols"]
    if o["kind"] == "vix_term":
        syms += o["near"] + o["far"]
    if o["kind"] == "fx":
        syms += o["pairs"]
    if s["kind"] == "etf":
        syms += s["symbols"]
    syms += j.get("fallback_etf", [])
    return list(dict.fromkeys(syms))


def benchmark_series(close: pd.DataFrame, market: dict, notes: list):
    b = market["benchmark"]
    sym, s = first_available(close, b.get("symbols", []))
    if s is not None:
        return s, b["name"] if sym == b["symbols"][0] else sym, []
    if "composite" in b:
        parts, used = [], []
        for country, alts in b["composite"].items():
            csym, cs = first_available(close, alts)
            if cs is None:
                notes.append(f"benchmark:{country}:missing")
                continue
            parts.append(np.log(cs).diff())
            used.append(f"{country}:{csym}")
        if not parts:
            raise RuntimeError("no benchmark data")
        r = pd.concat(parts, axis=1).mean(axis=1, skipna=True).fillna(0)
        return 100 * np.exp(r.cumsum()), b["name"], used
    raise RuntimeError(f"benchmark missing: {b.get('symbols')}")


def compute_market(key: str, provider, years: int = C.LOOKBACK_YEARS, overrides: dict | None = None) -> dict:
    market = apply_overrides(C.MARKETS[key], overrides)
    window = (overrides or {}).get("window", market.get("window", C.ZSCORE_WINDOW))
    market_basket = resolve_basket(market["basket"])
    notes: list[str] = []
    substitutions: list[str] = []
    close, vol = provider.prices(symbols_for(market), years)
    bench, bench_name, bench_parts = benchmark_series(close, market, notes)
    cal = bench.index
    close = close.reindex(cal).ffill(limit=5)
    vol = vol.reindex(cal)

    comps: dict[str, dict] = {}

    # 1 Momentum: index vs its 125-day average
    ma125 = bench.rolling(125).mean()
    comps["momentum"] = dict(raw=bench / ma125 - 1,
                             lines={"main": bench, "ref": ma125},
                             labels={"main": bench_name, "ref": "125d MA"}, unit="index")

    # 2 Strength: share of basket near 52-week highs minus near lows
    basket = [s for s in market_basket if s in close and close[s].notna().sum() > 300]
    missing_basket = sorted(set(market_basket) - set(basket))
    if missing_basket:
        notes.append("basket_missing:" + ",".join(missing_basket))
    bc = close[basket]
    hi = bc.rolling(252, min_periods=200).max()
    lo = bc.rolling(252, min_periods=200).min()
    valid = hi.notna()
    net = ((bc >= 0.98 * hi).astype(float) - (bc <= 1.02 * lo).astype(float)).where(valid)
    strength = net.mean(axis=1).rolling(5, min_periods=3).mean() * 100
    comps["strength"] = dict(raw=strength, lines={"main": strength},
                             labels={"main": "net % near 52w high"}, unit="pct")

    # 3 Breadth: advancing minus declining stocks (McClellan-style smoothing).
    # Price-only on purpose: the latest day's volume is often revised by the data
    # provider afterwards, which made a volume-weighted version jump between runs.
    daily = np.sign(bc.pct_change()).where(bc.notna() & bc.shift(1).notna()).mean(axis=1, skipna=True)
    breadth = daily.ewm(span=19, min_periods=19).mean() * 100
    comps["breadth"] = dict(raw=breadth, lines={"main": breadth},
                            labels={"main": "net advancing (19d EMA)"}, unit="osc")

    # 4 Options / currency risk appetite
    o = market["options"]
    if o["kind"] == "vix_term":
        _, near = first_available(close, o["near"])
        _, far = first_available(close, o["far"])
        if near is not None and far is not None:
            ratio = (near / far).reindex(cal).rolling(5, min_periods=3).mean()
            comps["options"] = dict(raw=-ratio, lines={"main": ratio},
                                    labels={"main": "VIX / VIX3M"}, unit="ratio", refline=1.0)
    else:
        devs, first_line = [], None
        for p in o["pairs"]:
            if p in close and close[p].notna().sum() > 300:
                px = close[p]
                devs.append(px / px.rolling(50).mean() - 1)
                if first_line is None:
                    first_line = (p, px)
            else:
                notes.append(f"fx_missing:{p}")
        if devs:
            raw = -pd.concat(devs, axis=1).mean(axis=1).rolling(5, min_periods=3).mean()
            comps["options"] = dict(raw=raw,
                                    lines={"main": first_line[1], "ref": first_line[1].rolling(50).mean()},
                                    labels={"main": first_line[0].replace("=X", ""), "ref": "50d MA"},
                                    unit="fx")
            substitutions.append("options->currency")

    # 5 Volatility
    v = market["volatility"]
    if v["kind"] == "implied":
        _, vix = first_available(close, v["symbols"])
        if vix is not None:
            vix = vix.reindex(cal)
            ma = vix.rolling(50).mean()
            comps["volatility"] = dict(raw=-(vix / ma - 1).rolling(5, min_periods=3).mean(), lines={"main": vix, "ref": ma},
                                       labels={"main": v["name"], "ref": "50d MA"}, unit="vol")
    else:
        rv = np.log(bench).diff().rolling(20).std() * np.sqrt(252) * 100
        ma = rv.rolling(50).mean()
        comps["volatility"] = dict(raw=-(rv / ma - 1).rolling(5, min_periods=3).mean(), lines={"main": rv, "ref": ma},
                                   labels={"main": "realised vol 20d", "ref": "50d MA"}, unit="vol")
        substitutions.append("volatility->realised")

    # 6 Safe haven demand: stocks vs government bonds over 20 days
    s = market["safe_haven"]
    eq20 = bench.pct_change(20)
    bond20 = None
    if s["kind"] == "etf":
        _, b = first_available(close, s["symbols"])
        if b is not None:
            bond20 = b.reindex(cal).pct_change(20)
    else:
        y = provider.riksbank(s["series"], years)
        if y is not None:
            y = y.reindex(cal).ffill(limit=5)
            bond20 = -s["duration"] * (y - y.shift(20)) / 100
    if bond20 is not None:
        diff = ((eq20 - bond20) * 100).rolling(5, min_periods=3).mean()
        comps["safe_haven"] = dict(raw=diff, lines={"main": diff},
                                   labels={"main": "stocks minus bonds, 20d %"}, unit="pct")
    else:
        notes.append("safe_haven:missing")

    # 7 Junk bond demand: high-yield credit spread (lower spread = greed)
    j = market["junk"]
    spread = provider.fred(j["series"], years)
    if spread is not None:
        spread = spread.reindex(cal).ffill(limit=7)
        comps["junk"] = dict(raw=-spread, lines={"main": spread},
                             labels={"main": j["name"] + " (%)"}, unit="pct")
    elif j.get("fallback_etf"):
        _, hy = first_available(close, j["fallback_etf"][:1])
        _, ig = first_available(close, j["fallback_etf"][1:])
        if hy is not None and ig is not None:
            d = (hy.pct_change(20) - ig.pct_change(20)) * 100
            comps["junk"] = dict(raw=d, lines={"main": d},
                                 labels={"main": f"{j['fallback_etf'][0]} minus {j['fallback_etf'][1]}, 20d %"}, unit="pct")
            substitutions.append("junk->etf")
    if "junk" not in comps:
        notes.append("junk:missing")

    for c in comps.values():
        c["score"] = zscore_to_score(c["raw"].reindex(cal), window)

    scores = pd.DataFrame({k: c["score"] for k, c in comps.items()})
    count = scores.notna().sum(axis=1)
    composite = scores.mean(axis=1, skipna=True).where(count >= 4).dropna()

    return dict(key=key, market=market, bench=bench, bench_name=bench_name,
                bench_parts=bench_parts, comps=comps, scores=scores,
                composite=composite, notes=notes, substitutions=substitutions)
