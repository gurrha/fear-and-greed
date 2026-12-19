import json
from datetime import date

import numpy as np
import pandas as pd
import pytest

from pipeline import build, engine, forecast, validate
from pipeline.sources import SyntheticProvider


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("data") / "web" / "data"
    summary = build.write(SyntheticProvider(seed=3, end="2026-12-18"), out)
    return out, summary


def test_rating_bands_cover_0_to_100():
    assert engine.rating(0) == "extreme_fear"
    assert engine.rating(24.9) == "extreme_fear"
    assert engine.rating(25) == "fear"
    assert engine.rating(50) == "neutral"
    assert engine.rating(56) == "greed"
    assert engine.rating(76) == "extreme_greed"
    assert engine.rating(100) == "extreme_greed"


def test_zscore_score_is_bounded_and_monotonic():
    raw = pd.Series(np.r_[np.zeros(300), np.linspace(0, 5, 50)] + np.random.default_rng(1).normal(0, .1, 350))
    s = engine.zscore_to_score(raw).dropna()
    assert s.between(0, 100).all()
    assert s.iloc[-1] > 90          # a big rise reads as greed
    assert engine.zscore_to_score(-raw).dropna().iloc[-1] < 10


def test_all_markets_built(built):
    out, summary = built
    assert summary["errors"] == {}
    for key in ("us", "nordic", "se"):
        d = json.loads((out / f"{key}.json").read_text())
        assert d["demo"] is True
        assert 0 <= d["score"] <= 100
        assert d["rating"] == engine.rating(d["score"])
        assert len(d["components"]) == 7
        assert d["quality"]["components_available"] == 7
        assert d["history"][-1][1] == d["score"]
        assert d["asof"] == d["history"][-1][0]
        for c in d["components"]:
            assert c["lines"]["main"], c["id"]
            assert 0 <= c["score"] <= 100


def test_component_directions_make_sense():
    """Rising market => momentum greed; spiking VIX => volatility fear."""
    p = SyntheticProvider(seed=5, end="2026-12-18")
    res = engine.compute_market("us", p)
    m = res["comps"]["momentum"]
    bench, ma = m["lines"]["main"], m["lines"]["ref"]
    above = (bench > ma * 1.03) & m["score"].notna()
    below = (bench < ma * 0.97) & m["score"].notna()
    assert m["score"][above].mean() > 60
    assert m["score"][below].mean() < 40
    v = res["comps"]["volatility"]
    hi = (v["lines"]["main"] > v["lines"]["ref"] * 1.3) & v["score"].notna()
    assert v["score"][hi].mean() < 35


def test_forecast_probabilities_and_no_lookahead():
    p = SyntheticProvider(seed=9, end="2026-12-18")
    res = engine.compute_market("se", p)
    fc = forecast.run(res["composite"], res["scores"], res["bench"])
    assert abs(sum(fc["probs"].values()) - 1) < 1e-9 and abs(sum(fc["probs_abs"].values()) - 1) < 1e-9
    assert fc["call"] in ("continue", "hold", "reverse")
    assert fc["range80"][0] <= fc["expected"] <= fc["range80"][1]
    # truncating the future must not change an earlier forecast's inputs
    cut = res["composite"].index[-40]
    f_full = forecast.features(res["composite"], res["scores"], res["bench"]).loc[:cut]
    f_cut = forecast.features(res["composite"].loc[:cut], res["scores"].loc[:cut], res["bench"].loc[:cut])
    pd.testing.assert_frame_equal(f_full, f_cut)


def test_composite_has_no_lookahead():
    p1 = SyntheticProvider(seed=4, end="2026-12-18")
    full = engine.compute_market("us", p1)["composite"]
    # same data but stop 60 days earlier: earlier values must be identical
    p2 = SyntheticProvider(seed=4, end="2026-12-18")
    close, vol = p2.prices(engine.symbols_for(__import__("pipeline.config", fromlist=["x"]).MARKETS["us"]), 10)
    cut = full.index[-60]

    class Trunc(SyntheticProvider):
        def prices(self, s, y):
            c, v = super().prices(s, y)
            return c.loc[:cut], v.loc[:cut]

        def fred(self, s, y):
            return super().fred(s, y).loc[:cut]

    part = engine.compute_market("us", Trunc(seed=4, end="2026-12-18"))["composite"]
    common = part.index.intersection(full.index)
    np.testing.assert_allclose(part[common].to_numpy(), full[common].to_numpy(), atol=1e-9)


def test_validator_flags_demo_and_stale(built):
    out, _ = built
    rep = validate.run(out, today=date(2026, 12, 18))
    checks = {(i["market"], i["check"]) for i in rep.critical}
    assert ("us", "demo") in checks  # demo data must never pass as real
    rep2 = validate.run(out, today=date(2027, 1, 30))
    assert any(i["check"] == "stale" for i in rep2.critical)


def test_validator_passes_clean_real_like_data(built, tmp_path):
    out, _ = built
    for f in out.iterdir():
        d = json.loads(f.read_text())
        if isinstance(d, dict) and "demo" in d:
            d["demo"] = False
        (tmp_path / f.name).write_text(json.dumps(d))
    (tmp_path.parent / "AUDIT.md").touch()
    rep = validate.run(tmp_path, today=date(2026, 12, 18))
    assert rep.critical == [], rep.critical


def test_missing_source_degrades_gracefully():
    class NoFred(SyntheticProvider):
        def fred(self, s, y):
            return None

        def riksbank(self, s, y):
            return None

    res = engine.compute_market("se", NoFred(seed=2, end="2026-12-18"))
    assert "safe_haven" not in res["comps"] and "safe_haven:missing" in res["notes"]
    assert "junk" in res["comps"] and "junk->etf" in res["substitutions"]  # ETF fallback kicks in
    assert res["composite"].between(0, 100).all()


def test_fred_and_riksbank_are_fetched_once_per_build():
    from pipeline.sources import LiveProvider
    p = LiveProvider.__new__(LiveProvider)
    p._cache, calls = {}, []
    p._fred = lambda s, y: calls.append(s) or pd.Series([1.0])
    p.fred("X", 10); p.fred("X", 10)
    assert calls == ["X"]
