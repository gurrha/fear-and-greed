"""Audit the published data. Exit code 1 on anything that would make the app wrong.

    python -m pipeline.validate [--live-crosscheck] [--cnn-reference]
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as C

DATA = Path(__file__).resolve().parent.parent / "web" / "data"
MIN_COMPONENTS = {"us": 6, "nordic": 5, "se": 5}


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, market, check, msg):
        self.items.append(dict(level=level, market=market, check=check, msg=msg))

    @property
    def critical(self):
        return [i for i in self.items if i["level"] == "critical"]


def business_days_between(a: date, b: date) -> int:
    return int(np.busday_count(a, b))


def check_market(rep: Report, key: str, d: dict, today: date):
    if d.get("demo"):
        rep.add("critical", key, "demo", "File contains DEMO data, not real market data")
    s = d.get("score")
    if s is None or not (0 <= s <= 100):
        rep.add("critical", key, "range", f"score out of range: {s}")
    hist = np.array([v for _, v in d["history"]], dtype=float)
    if np.isnan(hist).any() or hist.min() < 0 or hist.max() > 100:
        rep.add("critical", key, "history", "history has NaN or out-of-range values")
    dates = pd.to_datetime([x for x, _ in d["history"]])
    if not dates.is_monotonic_increasing or dates.has_duplicates:
        rep.add("critical", key, "history", "history dates not strictly increasing")
    lag = business_days_between(date.fromisoformat(d["asof"]), today)
    if lag > 4:
        rep.add("critical", key, "stale", f"latest data is {lag} business days old ({d['asof']})")
    elif lag > 2:
        rep.add("warn", key, "stale", f"latest data is {lag} business days old ({d['asof']})")
    jumps = np.abs(np.diff(hist[-260:]))
    if jumps.size and jumps.max() > 25:
        rep.add("warn", key, "jump", f"one-day move of {jumps.max():.1f} points in the last year")
    n = d["quality"]["components_available"]
    if n < 4:
        rep.add("critical", key, "components", f"only {n} of 7 components available")
    elif n < MIN_COMPONENTS[key]:
        rep.add("warn", key, "components", f"{n} of 7 components available")
    for c in d["components"]:
        if c["available"] and not (0 <= c["score"] <= 100):
            rep.add("critical", key, "component", f"{c['id']} score {c['score']}")
    for note in d["quality"]["notes"]:
        rep.add("warn", key, "source", note)
    p = d["forecast"]["probs"]
    if abs(sum(p.values()) - 1) > 0.01:
        rep.add("critical", key, "forecast", f"probabilities sum to {sum(p.values()):.3f}")
    bt = d["forecast"].get("backtest")
    if bt:
        rep.add("info", key, "forecast_skill",
                f"3-day hit rate {bt['accuracy']:.0%} (recent {bt['accuracy_recent']:.0%}) vs "
                f"best simple rule {max(bt['baseline_flat'], bt['baseline_persistence']):.0%}, n={bt['n']}")
    bench = d["benchmark"]["history"]
    if bench:
        b = np.array([v for _, v in bench], dtype=float)
        r = np.abs(np.diff(np.log(b[-260:])))
        if r.size and r.max() > 0.15:
            rep.add("warn", key, "benchmark", f"benchmark daily move of {r.max():.0%} — check data")


def fred_sp500():
    import io, requests
    key = os.environ.get("FRED_API_KEY")
    if key:
        r = requests.get("https://api.stlouisfed.org/fred/series/observations", timeout=60,
                         params={"series_id": "SP500", "api_key": key, "file_type": "json",
                                 "observation_start": (date.today().replace(day=1) - pd.Timedelta(days=90)).isoformat()})
        obs = r.json()["observations"]
        return pd.Series({pd.Timestamp(o["date"]): pd.to_numeric(o["value"], errors="coerce") for o in obs}).dropna()
    r = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv", params={"id": "SP500"},
                     timeout=60, headers={"User-Agent": "Mozilla/5.0"})
    df = pd.read_csv(io.StringIO(r.text))
    s = pd.to_numeric(df["SP500"], errors="coerce")
    s.index = pd.to_datetime(df[df.columns[0]])
    return s.dropna()


def live_crosscheck(rep: Report, data: dict):
    """Compare our S&P 500 closes (Yahoo) with an independent source (FRED / S&P Dow Jones)."""
    d = data.get("us")
    if not d:
        return
    try:
        ref = fred_sp500()
        ours = pd.Series({pd.Timestamp(x): v for x, v in d["benchmark"]["history"][-30:]})
        common = ours.index.intersection(ref.index)
        if len(common) < 5:
            rep.add("warn", "us", "crosscheck", "too few overlapping days with FRED SP500")
            return
        diff = (ours[common] / ref[common] - 1).abs().max()
        level = "critical" if diff > 0.01 else "info"
        rep.add(level, "us", "crosscheck", f"S&P 500 vs FRED max diff {diff:.3%} over {len(common)} days")
    except Exception as e:
        rep.add("warn", "us", "crosscheck", f"FRED SP500 unavailable: {str(e)[:100]}".replace(os.environ.get("FRED_API_KEY") or "\0", "***"))


def published_consistency(rep: Report, data: dict):
    """Same date, same index: a rebuilt value must not jump versus what is already live."""
    import requests
    base = os.environ.get("PAGES_URL")
    if not base:
        return
    for key, d in data.items():
        try:
            live = requests.get(f"{base.rstrip('/')}/data/{key}.json", timeout=30).json()
        except Exception:
            continue
        if live.get("demo"):
            continue
        old = dict(map(tuple, live["history"][-30:]))
        new = dict(map(tuple, d["history"][-30:]))
        common = [x for x in new if x in old]
        if not common:
            continue
        diff = max(abs(new[x] - old[x]) for x in common)
        level = "warn" if diff > 3 else "info"
        rep.add(level, key, "consistency", f"max change vs published values for the same dates: {diff:.1f} points")


def cnn_reference(rep: Report, data: dict):
    """Private sanity check only: how close is our US index to CNN's? Never published in the app."""
    import requests
    try:
        r = requests.get("https://production.dataviz.cnn.io/index/fearandgreed/graphdata",
                         headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
        pts = r.json()["fear_and_greed_historical"]["data"]
        cnn = pd.Series({pd.Timestamp(p["x"], unit="ms").normalize(): p["y"] for p in pts})
        ours = pd.Series({pd.Timestamp(x): v for x, v in data["us"]["history"]})
        common = ours.index.intersection(cnn.index)
        corr = ours[common].corr(cnn[common])
        mad = (ours[common] - cnn[common]).abs().mean()
        rep.add("info", "us", "cnn_reference",
                f"vs CNN over {len(common)} days: correlation {corr:.2f}, mean abs diff {mad:.1f} pts; "
                f"today ours {data['us']['score']} / CNN {cnn.iloc[-1]:.0f}")
    except Exception as e:
        rep.add("info", "us", "cnn_reference", f"CNN reference unavailable: {str(e)[:100]}")


def to_markdown(rep: Report, summary: dict) -> str:
    icon = {"critical": "🔴", "warn": "🟠", "info": "🔵"}
    lines = [f"# Market Mood data audit — {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC", ""]
    status = "FAILED" if rep.critical else "OK"
    lines.append(f"**Status: {status}** — {len(rep.critical)} critical, "
                 f"{sum(i['level']=='warn' for i in rep.items)} warnings")
    lines.append("")
    for k, m in summary.get("markets", {}).items():
        lines.append(f"- **{k}**: {m['score']} ({m['rating']}), as of {m['asof']}, outlook {m['forecast']['call']}")
    lines.append("")
    for i in sorted(rep.items, key=lambda x: ["critical", "warn", "info"].index(x["level"])):
        lines.append(f"- {icon[i['level']]} `{i['market']}` {i['check']}: {i['msg']}")
    failed = summary.get("fetch_log", {}).get("failed", [])
    if failed:
        lines += ["", "## Sources that failed in the last build", ""]
        lines += [f"- {f['source']}: {f['detail']}" for f in failed[:60]]
    return "\n".join(lines) + "\n"


def run(data_dir: Path = DATA, today: date | None = None, live=False, cnn=False) -> Report:
    today = today or date.today()
    rep = Report()
    summary = json.loads((data_dir / "summary.json").read_text())
    data = {}
    for key in C.MARKETS:
        f = data_dir / f"{key}.json"
        if not f.exists():
            rep.add("critical", key, "missing", f"{f.name} not found")
            continue
        data[key] = json.loads(f.read_text())
        check_market(rep, key, data[key], today)
    for key, err in summary.get("errors", {}).items():
        rep.add("critical", key, "build", err)
    if live:
        live_crosscheck(rep, data)
        published_consistency(rep, data)
    if cnn and "us" in data:
        cnn_reference(rep, data)
    (data_dir / "audit.json").write_text(json.dumps(
        {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
         "ok": not rep.critical, "items": rep.items}, indent=1))
    (data_dir.parent.parent / "AUDIT.md").write_text(to_markdown(rep, summary))
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-crosscheck", action="store_true")
    ap.add_argument("--cnn-reference", action="store_true",
                    default=os.environ.get("CNN_REFERENCE") == "1")
    a = ap.parse_args()
    rep = run(live=a.live_crosscheck, cnn=a.cnn_reference)
    for i in rep.items:
        print(f"[{i['level']}] {i['market']} {i['check']}: {i['msg']}")
    if rep.critical:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
