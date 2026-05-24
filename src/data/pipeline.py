from __future__ import annotations

import csv
import io
import json
import logging
import math
import os
import random
from datetime import datetime, timedelta
from typing import Any, Callable

try:
    import numpy as np
    _HAS_NUMPY = True
except ModuleNotFoundError:
    _HAS_NUMPY = False

try:
    import urllib.request
    import urllib.error
    _HAS_URLLIB = True
except ModuleNotFoundError:
    _HAS_URLLIB = False

logger = logging.getLogger(__name__)


class DataPipeline:

    def __init__(self, cache_ttl_seconds: int = 300):
        self.cache_ttl_seconds = cache_ttl_seconds
        self._cache: dict[str, tuple[Any, float]] = {}

    def _cache_get(self, key: str) -> Any | None:
        if key in self._cache:
            data, ts = self._cache[key]
            if (datetime.now() - ts).total_seconds() < self.cache_ttl_seconds:
                return data
            del self._cache[key]
        return None

    def _cache_set(self, key: str, data: Any) -> None:
        self._cache[key] = (data, datetime.now())

    def from_csv(
        self,
        filepath: str | None = None,
        text: str | None = None,
        tickers: list[str] | None = None,
        date_col: str = "date",
        price_col: str | None = None,
    ) -> dict[str, Any]:
        cache_key = f"csv:{filepath}:{hash(text)}"
        cached = self._cache_get(cache_key)
        if cached:
            return cached

        if filepath:
            with open(filepath) as f:
                reader = csv.DictReader(f)
                rows = list(reader)
        elif text:
            reader = csv.DictReader(io.StringIO(text))
            rows = list(reader)
        else:
            return {"status": "error", "error": "filepath or text required"}

        if not rows:
            return {"status": "error", "error": "Empty CSV data"}

        dates = [r.get(date_col, "") for r in rows]

        result: dict[str, Any] = {
            "status": "ok",
            "source": "csv",
            "total_rows": len(rows),
            "columns": list(rows[0].keys()) if rows else [],
            "tickers": [],
            "data": {},
        }

        if tickers:
            result["tickers"] = tickers
            for t in tickers:
                values = []
                for r in rows:
                    val = r.get(t)
                    if val is not None and val.strip():
                        try:
                            values.append(float(val))
                        except ValueError:
                            values.append(None)
                    else:
                        values.append(None)
                result["data"][t] = {
                    "dates": dates,
                    "values": values,
                    "clean": [v for v in values if v is not None],
                }
        else:
            numeric_cols = [c for c in rows[0].keys() if c != date_col and _is_numeric_col(rows, c)]
            result["tickers"] = numeric_cols
            for c in numeric_cols:
                values = []
                for r in rows:
                    try:
                        values.append(float(r[c]) if r[c].strip() else None)
                    except (ValueError, TypeError):
                        values.append(None)
                result["data"][c] = {
                    "dates": dates,
                    "values": values,
                    "clean": [v for v in values if v is not None],
                }

        self._cache_set(cache_key, result)
        return result

    def from_json(
        self,
        filepath: str | None = None,
        data: list | dict | None = None,
    ) -> dict[str, Any]:
        cache_key = f"json:{filepath}:{hash(str(data))}"
        cached = self._cache_get(cache_key)
        if cached:
            return cached

        if filepath:
            with open(filepath) as f:
                raw = json.load(f)
        elif data is not None:
            raw = data
        else:
            return {"status": "error", "error": "filepath or data required"}

        result = {
            "status": "ok",
            "source": "json",
            "data": raw,
        }
        self._cache_set(cache_key, result)
        return result

    def from_dir(
        self,
        dir_path: str,
        pattern: str = "*.csv",
    ) -> dict[str, Any]:
        import glob

        files = glob.glob(os.path.join(dir_path, pattern))
        results = {}
        for fpath in sorted(files):
            name = os.path.splitext(os.path.basename(fpath))[0]
            res = self.from_csv(filepath=fpath)
            results[name] = res
        return {
            "status": "ok",
            "source": "dir",
            "files_loaded": len(files),
            "results": results,
        }

    def from_api(
        self,
        tickers: list[str],
        start_date: str | None = None,
        end_date: str | None = None,
        data_types: list[str] | None = None,
    ) -> dict[str, Any]:
        if data_types is None:
            data_types = ["prices"]

        from src.data.cache import get_cache
        from src.tools.api import get_prices, get_financial_metrics, get_company_news, get_insider_trades

        api_cache = get_cache()
        results: dict[str, Any] = {}
        errors: list[str] = []
        api_map = {
            "prices": ("get_prices", get_prices),
            "financial_metrics": ("get_financial_metrics", get_financial_metrics),
            "news": ("get_company_news", get_company_news),
            "insider_trades": ("get_insider_trades", get_insider_trades),
        }

        for ticker in tickers:
            ticker_data: dict[str, Any] = {}
            for dt in data_types:
                if dt not in api_map:
                    continue
                name, fn = api_map[dt]
                try:
                    if dt == "prices":
                        resp = fn(ticker, start_date or "2020-01-01", end_date or "2024-12-31")
                    elif dt == "financial_metrics":
                        resp = fn(ticker, end_date or "2024-12-31", limit=10)
                    elif dt == "insider_trades":
                        resp = fn(ticker, end_date or "2024-12-31", start_date=start_date or "2020-01-01", limit=1000)
                    elif dt == "news":
                        resp = fn(ticker, end_date or "2024-12-31", start_date=start_date or "2020-01-01", limit=1000)
                    else:
                        resp = fn(ticker)
                    if resp is not None and not isinstance(resp, str):
                        ticker_data[name] = resp
                    else:
                        errors.append(f"{ticker}/{dt}: no data")
                except Exception as e:
                    errors.append(f"{ticker}/{dt}: {e}")
            results[ticker] = ticker_data

        return {
            "status": "ok" if not errors else "partial",
            "source": "api",
            "tickers": tickers,
            "data_types": data_types,
            "results": results,
            "errors": errors if errors else None,
            "tickers_loaded": len([t for t in results if results[t]]),
        }

    def generate_synthetic(
        self,
        tickers: list[str],
        n_days: int = 252,
        start_date: str | None = None,
        base_price: float = 100.0,
        mu: float = 0.05,
        sigma: float = 0.2,
        seed: int | None = 42,
    ) -> dict[str, Any]:
        if _HAS_NUMPY:
            rs = np.random.RandomState(seed)
            n = len(tickers)
            cov = np.eye(n) * (sigma ** 2)
            cov += (1 - np.eye(n)) * sigma * sigma * 0.3
            L = np.linalg.cholesky(cov)
            raw_returns = rs.randn(n_days, n) @ L.T
            returns = mu / 252 + raw_returns
            prices = base_price * np.exp(np.cumsum(returns, axis=0))
            data: dict[str, Any] = {}
            if start_date:
                base_date = datetime.strptime(start_date, "%Y-%m-%d")
            else:
                base_date = datetime.now() - timedelta(days=n_days)
            dates = [(base_date + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(n_days)]
            for j, t in enumerate(tickers):
                data[t] = {
                    "dates": dates,
                    "values": [round(float(prices[i, j]), 4) for i in range(n_days)],
                    "returns": [round(float(returns[i, j]), 6) for i in range(n_days)],
                }
        else:
            rng = random.Random(seed)
            dt = 1.0 / 252
            sqrt_dt = math.sqrt(dt)
            n = len(tickers)
            data = {}
            if start_date:
                base_date = datetime.strptime(start_date, "%Y-%m-%d")
            else:
                base_date = datetime.now() - timedelta(days=n_days)
            dates = [(base_date + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(n_days)]
            for t in tickers:
                p = base_price
                vals = []
                rets = []
                for _ in range(n_days):
                    z = _box_muller(rng.random(), rng.random())
                    r = mu * dt + sigma * sqrt_dt * z
                    p *= math.exp(r)
                    vals.append(round(p, 4))
                    rets.append(round(r, 6))
                data[t] = {"dates": dates, "values": vals, "returns": rets}

        return {
            "status": "ok",
            "source": "synthetic",
            "tickers": tickers,
            "n_days": n_days,
            "base_price": base_price,
            "mu": mu,
            "sigma": sigma,
            "data": data,
        }

    def from_yahoo(
        self,
        tickers: list[str],
        start_date: str | None = None,
        end_date: str | None = None,
        interval: str = "1d",
    ) -> dict[str, Any]:
        if not _HAS_URLLIB:
            return {"status": "error", "error": "urllib is required (standard library)"}
        end = end_date or datetime.now().strftime("%Y-%m-%d")
        start = start_date or (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
        period1 = int(datetime.strptime(start, "%Y-%m-%d").timestamp())
        period2 = int(datetime.strptime(end, "%Y-%m-%d").timestamp())
        cache_key = f"yahoo:{','.join(tickers)}:{start}:{end}:{interval}"
        cached = self._cache_get(cache_key)
        if cached:
            return cached

        data: dict[str, dict] = {}
        status = "ok"
        errors = []
        for ticker in tickers:
            url = (
                f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
                f"?period1={period1}&period2={period2}&interval={interval}"
            )
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=30) as resp:
                    result = json.loads(resp.read().decode())
                chart = result.get("chart", {}).get("result", [{}])[0]
                timestamps = chart.get("timestamp", [])
                quotes = chart.get("indicators", {}).get("quote", [{}])[0]
                opens = quotes.get("open", [])
                closes = quotes.get("close", [])
                highs = quotes.get("high", [])
                lows = quotes.get("low", [])
                volumes = quotes.get("volume", [])
                dates = [datetime.fromtimestamp(ts).strftime("%Y-%m-%d") for ts in timestamps]
                data[ticker] = {
                    "dates": dates,
                    "open": [round(v, 4) if v else 0 for v in opens],
                    "high": [round(v, 4) if v else 0 for v in highs],
                    "low": [round(v, 4) if v else 0 for v in lows],
                    "values": [round(v, 4) if v else 0 for v in closes],
                    "volume": [int(v) if v else 0 for v in volumes],
                }
            except Exception as e:
                errors.append(f"{ticker}: {e}")
                status = "partial"

        result = {"status": status, "source": "yahoo", "tickers": tickers, "data": data}
        if errors:
            result["errors"] = errors
        self._cache_set(cache_key, result)
        return result

    def to_dataframe(self, pipeline_result: dict[str, Any], ticker: str | None = None) -> Any:
        try:
            import pandas as pd
        except ModuleNotFoundError:
            raise ImportError("pandas is required for to_dataframe. Install with: pip install pandas")
        data = pipeline_result.get("data", {})
        if ticker:
            data = {ticker: data.get(ticker, {})}
        dfs = {}
        for t, tdata in data.items():
            dates = tdata.get("dates", [])
            values = tdata.get("values", [])
            if dates and values:
                dfs[t] = pd.DataFrame({"date": pd.to_datetime(dates), t: values}).set_index("date")
        if not dfs:
            return pd.DataFrame()
        result = pd.concat(dfs.values(), axis=1, keys=[list(dfs.keys())])
        result.columns = result.columns.droplevel(0)
        return result


def _box_muller(u1: float, u2: float) -> float:
    return math.sqrt(-2.0 * math.log(u1 + 1e-10)) * math.cos(2.0 * math.pi * u2)


def _is_numeric_col(rows: list[dict], col: str) -> bool:
    for r in rows[:5]:
        val = r.get(col, "")
        if val and val.strip():
            try:
                float(val)
                return True
            except ValueError:
                return False
    return False
