"""Build the JSON files the app reads.

    python -m pipeline.build              # live data
    python -m pipeline.build --demo       # synthetic data, clearly flagged
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as C
from . import engine, forecast
from .sources import LiveProvider, SyntheticProvider

OUT = Path(__file__).resolve().parent.parent / "web" / "data"


def _r(v, nd=2):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    return round(float(v), nd)


def _series(s: pd.Series, n: int | None = None, nd=2):
    s = s.dropna()
    if n:
        s = s.iloc[-n:]
    return [[d.strftime("%Y-%m-%d"), _r(v, nd)] for d, v in s.items()]


def _ago(s: pd.Series, n: int):
    s = s.dropna()
    return _r(s.iloc[-1 - n], 1) if len(s) > n else None


def analogs(composite: pd.Series, bench: pd.Series, horizon=21) -> dict:
    """What the benchmark did over the next month when the index was in today's band."""
    fwd = bench.reindex(composite.index).shift(-horizon) / bench.reindex(composite.index) - 1
    df = pd.DataFrame({"s": composite, "f": fwd}).dropna()
    df["band"] = df["s"].map(engine.rating)
    out = {}
    for _, _, name in C.BANDS:
        sub = df[df["band"] == name]["f"]
        if len(sub) >= 20:
            out[name] = dict(n=int(len(sub)), mean=_r(sub.mean() * 100), median=_r(sub.median() * 100),
                             positive=_r((sub > 0).mean() * 100, 0))
    allf = df["f"]
    out["all"] = dict(n=int(len(allf)), mean=_r(allf.mean() * 100), median=_r(allf.median() * 100),
                      positive=_r((allf > 0).mean() * 100, 0))
    out["horizon_days"] = horizon
    return out


def correlation(composite: pd.Series, bench: pd.Series) -> dict:
    df = pd.DataFrame({"s": composite.diff(), "b": bench.reindex(composite.index).pct_change()}).dropna()
    roll = df["s"].rolling(60).corr(df["b"])
    lv = pd.DataFrame({"s": composite, "b": bench.reindex(composite.index)}).dropna().iloc[-252:]
    return dict(
        rolling60=_series(roll, 520, 3),
        current60=_r(roll.dropna().iloc[-1], 2) if roll.notna().any() else None,
        one_year=_r(df["s"].iloc[-252:].corr(df["b"].iloc[-252:]), 2),
        level_one_year=_r(lv["s"].corr(lv["b"]), 2),
        all_history=_r(df["s"].corr(df["b"]), 2),
    )


def build_market(key: str, provider) -> dict:
    res = engine.compute_market(key, provider)
    comp = res["composite"]
    bench = res["bench"]
    asof = comp.index[-1]
    score = float(comp.iloc[-1])

    components = []
    for cid in C.COMPONENT_IDS:
        c = res["comps"].get(cid)
        if c is None or c["score"].dropna().empty:
            components.append(dict(id=cid, available=False))
            continue
        sc = c["score"].dropna()
        components.append(dict(
            id=cid, available=True,
            score=_r(sc.iloc[-1], 1), rating=engine.rating(sc.iloc[-1]),
            change_week=_r(sc.iloc[-1] - sc.iloc[-6], 1) if len(sc) > 6 else None,
            unit=c["unit"], labels=c["labels"], refline=c.get("refline"),
            lines={k: _series(v.reindex(comp.index), C.HISTORY_POINTS_COMPONENT, 3)
                   for k, v in c["lines"].items()},
            score_history=_series(sc, C.HISTORY_POINTS_COMPONENT, 1),
        ))

    fc = forecast.run(comp, res["scores"], bench)
    comp_trend = {cid: _r(res["scores"][cid].diff(3).iloc[-1], 1)
                  for cid in res["scores"].columns if res["scores"][cid].notna().any()}

    return dict(
        market=key,
        name=res["market"]["name"],
        demo=provider.demo,
        asof=asof.strftime("%Y-%m-%d"),
        generated=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        score=_r(score, 1),
        rating=engine.rating(score),
        previous={"close": _ago(comp, 1), "week": _ago(comp, 5),
                  "month": _ago(comp, 21), "year": _ago(comp, 252)},
        history=_series(comp, None, 1),
        benchmark=dict(name=res["bench_name"], parts=res["bench_parts"],
                       history=_series(bench.reindex(comp.index), None, 2)),
        correlation=correlation(comp, bench),
        components=components,
        component_trend_3d=comp_trend,
        forecast=fc,
        analogs=analogs(comp, bench),
        quality=dict(
            components_available=sum(1 for c in components if c["available"]),
            substitutions=res["substitutions"],
            notes=res["notes"],
        ),
    )


def write(provider, out: Path = OUT, markets=("us", "nordic", "se")) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    summary = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "demo": provider.demo, "markets": {}}
    errors = {}
    for key in markets:
        try:
            data = build_market(key, provider)
        except Exception as e:  # keep yesterday's file rather than publish garbage
            errors[key] = repr(e)[:300]
            continue
        print(f"[{key}] {data['asof']} score {data['score']} | " + ", ".join(
            f"{c['id']}={c['score'] if c['available'] else 'n/a'}" for c in data["components"])
            + f" | subs={data['quality']['substitutions']}")
        (out / f"{key}.json").write_text(json.dumps(data, separators=(",", ":"), allow_nan=False))
        summary["markets"][key] = dict(
            score=data["score"], rating=data["rating"], asof=data["asof"],
            previous=data["previous"], forecast=dict(call=data["forecast"]["call"],
                                                     expected=data["forecast"]["expected"],
                                                     probs=data["forecast"]["probs"],
                                                     confidence=data["forecast"]["confidence"]),
            spark=[v for _, v in data["history"][-30:]])
    summary["errors"] = errors
    summary["fetch_log"] = {"ok": len(provider.log.ok), "failed": provider.log.failed}
    (out / "summary.json").write_text(json.dumps(summary, separators=(",", ":"), allow_nan=False))
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    provider = SyntheticProvider() if a.demo else LiveProvider()
    s = write(provider, Path(a.out))
    print(json.dumps({k: v for k, v in s.items() if k != "fetch_log"}, indent=1)[:2000])
    print("failed sources:", len(s["fetch_log"]["failed"]))
    for f in s["fetch_log"]["failed"]:
        print("  -", f["source"], f["detail"])
    if s["errors"]:
        raise SystemExit(f"markets failed: {list(s['errors'])}")


if __name__ == "__main__":
    main()
