"""Method variants side by side, for calibration.

Prints our own US index for each variant: today's component scores and the
composite today, at the previous close, 1 week, 1 month and 1 year ago.
Comparison with any outside reference is done outside this repository.

    python -m pipeline.calibrate
"""
from __future__ import annotations

import itertools

from . import engine
from .sources import LiveProvider

GRID = {
    "basket": ["top50", "sp500", "sp500_nyse"],
    "safe_haven_symbols": [["TLT"], ["IEF"]],
    "window": [252, 504, 756],
}
OFFSETS = {"now": 0, "close": 1, "week": 5, "month": 21, "year": 252}


def main():
    p = LiveProvider()
    print("variant | " + " ".join(OFFSETS) + " | momentum strength breadth options volatility safe_haven junk")
    for basket, bond, window in itertools.product(*GRID.values()):
        ov = {"safe_haven_symbols": bond, "window": window}
        if basket != "top50":
            ov["basket"] = basket
        res = engine.compute_market("us", p, overrides=ov)
        c = res["composite"].dropna()
        pts = " ".join(f"{c.iloc[-1 - o]:5.1f}" for o in OFFSETS.values())
        comps = " ".join(f"{res['comps'][k]['score'].dropna().iloc[-1]:5.1f}" if k in res["comps"] else "  n/a"
                         for k in engine.C.COMPONENT_IDS)
        print(f"CAL {basket}|{bond[0]}|{window} | {c.index[-1].date()} | {pts} | {comps}", flush=True)


if __name__ == "__main__":
    main()
