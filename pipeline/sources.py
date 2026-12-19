"""Data providers.

LiveProvider fetches free public market data (Yahoo Finance via yfinance,
FRED, Riksbank). SyntheticProvider makes deterministic fake data so the whole
pipeline can be tested offline; anything it produces is flagged demo=True.
"""
from __future__ import annotations

import io
import os
import zlib
import time
from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np
import pandas as pd

UA = {"User-Agent": "Mozilla/5.0 (MarketMood data pipeline; +https://github.com)"}


@dataclass
class FetchLog:
    ok: list = field(default_factory=list)
    failed: list = field(default_factory=list)

    def record(self, name: str, success: bool, detail: str = ""):
        (self.ok if success else self.failed).append({"source": name, "detail": detail})


class Provider:
    demo = False

    def __init__(self):
        self.log = FetchLog()

    # Each returns a DataFrame indexed by date (tz-naive, normalised)
    def prices(self, symbols: list[str], years: int) -> tuple[pd.DataFrame, pd.DataFrame]:
        raise NotImplementedError

    def fred(self, series: str, years: int) -> pd.Series | None:
        raise NotImplementedError

    def riksbank(self, series: str, years: int) -> pd.Series | None:
        raise NotImplementedError


def _norm(series):
    """tz-naive, date-only index without duplicates, so series from any source line up."""
    s = series.copy()
    idx = pd.to_datetime(s.index)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    s.index = idx.normalize()
    return s[~s.index.duplicated(keep="last")].sort_index()


def _clean_index(df):
    idx = pd.to_datetime(df.index)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    df.index = idx.normalize()
    df = df[~df.index.duplicated(keep="last")]
    return df.sort_index()


class LiveProvider(Provider):
    def __init__(self, retries: int = 3):
        super().__init__()
        self.retries = retries
        self._cache = {}
        # The FRED CSV download is often refused from cloud runners. Mixing it with the
        # ETF fallback would make the index jump between runs, so use FRED only via the API.
        self.allow_fred_csv = False
        import requests  # noqa: F401  (fail early if missing)

    def _get(self, url, **kw):
        import requests
        last = None
        for attempt in range(self.retries):
            try:
                r = requests.get(url, headers=UA, timeout=60, **kw)
                if r.status_code == 200:
                    return r
                last = f"HTTP {r.status_code}"
            except Exception as e:  # network hiccup
                last = str(e)
            time.sleep(2 * (attempt + 1))
        raise RuntimeError(last)

    def prices(self, symbols, years):
        """Fetch daily closes and volumes; symbols already fetched in this run come from memory."""
        want = list(dict.fromkeys(symbols))
        cache = self._cache.setdefault(("prices", years), {})
        missing = [s for s in want if s not in cache]
        if missing:
            c, v = self._download(missing, years)
            for s in missing:
                cache[s] = (_norm(c[s]), _norm(v[s])) if s in c else None
        got = {s: cache[s] for s in want if cache.get(s) is not None}
        close = pd.DataFrame({s: cv[0] for s, cv in got.items()})
        vol = pd.DataFrame({s: cv[1] for s, cv in got.items()})
        return _clean_index(close) if len(close.columns) else close, _clean_index(vol) if len(vol.columns) else vol

    def _download(self, symbols, years):
        import yfinance as yf
        closes, vols = {}, {}
        for chunk_start in range(0, len(symbols), 40):
            chunk = symbols[chunk_start:chunk_start + 40]
            for attempt in range(self.retries):
                try:
                    data = yf.download(chunk, period=f"{years}y", interval="1d",
                                       auto_adjust=True, progress=False,
                                       group_by="ticker", threads=False)
                    break
                except Exception:
                    time.sleep(3 * (attempt + 1))
            else:
                data = None
            for s in chunk:
                try:
                    sub = data[s] if len(chunk) > 1 else data
                    c = sub["Close"].dropna()
                    if len(c) < 30:
                        raise ValueError("too few rows")
                    closes[s] = c
                    vols[s] = sub["Volume"].reindex(c.index)
                    self.log.record(f"yahoo:{s}", True, f"{len(c)} rows")
                except Exception:
                    pass
        # second chance, one symbol at a time (batch downloads drop symbols now and then)
        for s in symbols:
            if s in closes:
                continue
            err = "no data"
            for attempt in range(self.retries):
                try:
                    h = yf.Ticker(s).history(period=f"{years}y", interval="1d", auto_adjust=True)
                    c = h["Close"].dropna()
                    if len(c) >= 30:
                        idx = pd.to_datetime(c.index)
                        if idx.tz is not None:
                            idx = idx.tz_localize(None)
                        c = pd.Series(c.to_numpy(), index=idx.normalize())
                        v = pd.Series(h["Volume"].to_numpy(), index=c.index)
                        closes[s], vols[s] = c, v
                        self.log.record(f"yahoo:{s}", True, f"{len(c)} rows (retry)")
                        break
                    err = "too few rows"
                except Exception as e:
                    err = str(e)[:120]
                time.sleep(1.5 * (attempt + 1))
            else:
                self.log.record(f"yahoo:{s}", False, err)
        return closes, vols

    def fred(self, series, years):
        key = ("fred", series)
        if key in self._cache:
            return self._cache[key]
        self._cache[key] = out = self._fred(series, years)
        return out

    def _fred(self, series, years):
        key = os.environ.get("FRED_API_KEY")
        if not key and not self.allow_fred_csv:
            self.log.record(f"fred:{series}", True, "skipped: no FRED_API_KEY, using ETF measure")
            return None
        if key:  # official API: more reliable from cloud runners than the CSV download
            try:
                start = (date.today() - timedelta(days=365 * years + 30)).isoformat()
                r = self._get("https://api.stlouisfed.org/fred/series/observations",
                              params={"series_id": series, "api_key": key, "file_type": "json",
                                      "observation_start": start})
                obs = r.json()["observations"]
                s = pd.Series({pd.Timestamp(o["date"]): pd.to_numeric(o["value"], errors="coerce") for o in obs}).dropna()
                if len(s) > 30:
                    self.log.record(f"fred-api:{series}", True, f"{len(s)} rows")
                    return s.sort_index()
            except Exception as e:
                self.log.record(f"fred-api:{series}", False, str(e)[:120].replace(key, "***"))
        try:
            start = (date.today() - timedelta(days=365 * years + 30)).isoformat()
            r = self._get("https://fred.stlouisfed.org/graph/fredgraph.csv",
                          params={"id": series, "cosd": start})
            df = pd.read_csv(io.StringIO(r.text))
            date_col = df.columns[0]
            s = pd.to_numeric(df[series], errors="coerce")
            s.index = pd.to_datetime(df[date_col])
            s = s.dropna()
            self.log.record(f"fred:{series}", len(s) > 30, f"{len(s)} rows")
            return _clean_index(s.to_frame())[series] if len(s) > 30 else None
        except Exception as e:
            self.log.record(f"fred:{series}", False, str(e)[:120])
            return None

    def riksbank(self, series, years):
        key = ("riksbank", series)
        if key not in self._cache:
            self._cache[key] = self._riksbank(series, years)
        return self._cache[key]

    def _riksbank(self, series, years):
        try:
            start = (date.today() - timedelta(days=365 * years + 30)).isoformat()
            end = date.today().isoformat()
            r = self._get(f"https://api.riksbank.se/swea/v1/Observations/{series}/{start}/{end}")
            rows = r.json()
            s = pd.Series({pd.Timestamp(x["date"]): float(x["value"]) for x in rows
                           if x.get("value") is not None})
            self.log.record(f"riksbank:{series}", len(s) > 30, f"{len(s)} rows")
            return s.sort_index() if len(s) > 30 else None
        except Exception as e:
            self.log.record(f"riksbank:{series}", False, str(e)[:120])
            return None


class SyntheticProvider(Provider):
    """Deterministic, realistic-looking fake data. Never shown as real."""
    demo = True

    def __init__(self, seed: int = 7, end: str | None = None):
        super().__init__()
        self.seed = seed
        self.end = pd.Timestamp(end) if end else pd.Timestamp(date.today())
        self._market = None

    def _dates(self, years):
        return pd.bdate_range(end=self.end, periods=252 * years)

    def _factor(self, years):
        # common market factor with volatility regimes
        if self._market is not None and len(self._market) == 252 * years:
            return self._market
        rng = np.random.default_rng(self.seed)
        n = 252 * years
        vol = np.empty(n)
        v = 0.01
        for i in range(n):
            v = 0.97 * v + 0.03 * 0.01 + 0.0015 * rng.standard_normal()
            vol[i] = min(max(v, 0.004), 0.04)
        ret = 0.0003 + vol * rng.standard_normal(n)
        self._market = pd.Series(ret, index=self._dates(years)), pd.Series(vol, index=self._dates(years))
        return self._market

    def prices(self, symbols, years):
        mret, mvol = self._factor(years)
        idx = mret.index
        closes, vols = {}, {}
        for s in symbols:
            rng = np.random.default_rng(zlib.crc32(s.encode()) ^ self.seed)
            if s.startswith("^VIX") or s in ("^VIX3M",):
                base = 100 * mvol.to_numpy() * np.sqrt(252) * (0.9 if s == "^VIX" else 1.0)
                lvl = base * (1 + 0.04 * rng.standard_normal(len(idx)))
                if s == "^VIX3M":
                    lvl = 0.85 * lvl + 0.15 * 19
                closes[s] = pd.Series(np.maximum(lvl, 9), index=idx)
                vols[s] = pd.Series(0.0, index=idx)
                continue
            if s.endswith("=X"):  # FX: krona weakens when market falls
                r = -0.25 * mret.to_numpy() + 0.003 * rng.standard_normal(len(idx))
                closes[s] = pd.Series(11 * np.exp(np.cumsum(r)), index=idx)
                vols[s] = pd.Series(0.0, index=idx)
                continue
            beta = -0.3 if s in ("TLT", "IEF") else (0.4 if s == "HYG" else rng.uniform(0.7, 1.3))
            idio = 0.002 if s.startswith("^") else 0.012
            r = beta * mret.to_numpy() + idio * rng.standard_normal(len(idx))
            closes[s] = pd.Series(100 * np.exp(np.cumsum(r)), index=idx)
            v = 1e6 * (1 + 3 * np.abs(r) / 0.01) * rng.uniform(0.5, 1.5, len(idx))
            vols[s] = pd.Series(v, index=idx)
            self.log.record(f"synthetic:{s}", True)
        return pd.DataFrame(closes), pd.DataFrame(vols)

    def fred(self, series, years):
        mret, mvol = self._factor(years)
        base = 3.0 if "H0A0" in series else 3.8
        spread = base + 120 * (mvol - 0.01) - 8 * mret.rolling(20, min_periods=1).sum()
        self.log.record(f"synthetic:{series}", True)
        return spread.clip(lower=1.5)

    def riksbank(self, series, years):
        mret, _ = self._factor(years)
        y = 2.0 + 15 * mret.cumsum() * 0.05
        self.log.record(f"synthetic:{series}", True)
        return y
