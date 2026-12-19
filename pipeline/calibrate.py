"""Private calibration: how close does each method variant track CNN's Fear & Greed index?

CNN's data is used only here, as a yardstick for choosing our own method. It is
never written to the app's data files.

    python -m pipeline.calibrate
"""
from __future__ import annotations

import itertools
import json

import numpy as np
import pandas as pd
import requests

from . import engine
from .sources import LiveProvider

CNN_URL = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
CNN_COMPONENTS = {
    "momentum": "market_momentum_sp500", "strength": "stock_price_strength",
    "breadth": "stock_price_breadth", "options": "put_call_options",
    "volatility": "market_volatility_vix", "safe_haven": "safe_haven_demand",
    "junk": "junk_bond_demand",
}

GRID = {
    "basket": ["top50", "sp500", "sp500_nyse"],
    "safe_haven_symbols": [["TLT"], ["IEF"]],
    "window": [252, 504, 756],
}


def cnn():
    r = requests.get(CNN_URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
    d = r.json()
    hist = pd.Series({pd.Timestamp(p["x"], unit="ms").normalize(): float(p["y"])
                      for p in d["fear_and_greed_historical"]["data"]})
    hist = hist[~hist.index.duplicated(keep="last")].sort_index()
    comps = {k: d.get(v, {}).get("score") for k, v in CNN_COMPONENTS.items()}
    return hist, comps, float(d["fear_and_greed"]["score"])


def compare(ours: pd.Series, ref: pd.Series) -> dict:
    common = ours.index.intersection(ref.index)
    a, b = ours[common], ref[common]
    last = common[-252:]
    return dict(n=len(common), corr=a.corr(b), mae=(a - b).abs().mean(), bias=(a - b).mean(),
                corr_1y=a[last].corr(b[last]), mae_1y=(a[last] - b[last]).abs().mean(),
                corr_chg=a.diff(5).corr(b.diff(5)))


def main():
    ref, ref_comps, ref_now = cnn()
    print(f"CNN history: {len(ref)} days {ref.index[0].date()}..{ref.index[-1].date()}, today {ref_now:.1f}")
    p = LiveProvider()
    results = []
    for basket, bond, window in itertools.product(*GRID.values()):
        ov = {"safe_haven_symbols": bond, "window": window}
        if basket != "top50":
            ov["basket"] = basket
        res = engine.compute_market("us", p, overrides=ov)
        m = compare(res["composite"], ref)
        comp_now = {k: round(float(c["score"].dropna().iloc[-1]), 1) for k, c in res["comps"].items()}
        results.append(dict(basket=basket, bond=bond[0], window=window, today=round(float(res["composite"].iloc[-1]), 1),
                            **{k: round(float(v), 3) for k, v in m.items() if k != "n"}, n=m["n"], comps=comp_now))
        print(f"{basket:11s} {bond[0]:4s} w={window:4d} today={results[-1]['today']:5.1f} "
              f"corr={m['corr']:.3f} mae={m['mae']:5.1f} bias={m['bias']:+5.1f} "
              f"corr1y={m['corr_1y']:.3f} mae1y={m['mae_1y']:5.1f} corr5d={m['corr_chg']:.3f}", flush=True)
    results.sort(key=lambda r: (r["mae"] - 10 * r["corr"]))
    best = results[0]
    print("\nBEST:", json.dumps({k: v for k, v in best.items() if k != "comps"}))
    print("component scores today (ours best vs CNN):")
    for k in CNN_COMPONENTS:
        print(f"  {k:11s} ours {best['comps'].get(k)}  cnn {ref_comps.get(k)}")

    # one-indicator-at-a-time view: how well does each of our components track CNN's composite?
    res = engine.compute_market("us", p, overrides={"basket": best["basket"] if best["basket"] != "top50" else engine.C.MARKETS["us"]["basket"],
                                                    "safe_haven_symbols": [best["bond"]], "window": best["window"]})
    print("\ncorrelation of each of our components with CNN's composite:")
    for k, c in res["comps"].items():
        mm = compare(c["score"].dropna(), ref)
        print(f"  {k:11s} corr={mm['corr']:.3f}")


if __name__ == "__main__":
    main()
