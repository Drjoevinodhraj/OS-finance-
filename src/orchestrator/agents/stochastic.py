from __future__ import annotations

import json
import logging
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)


def _check_available() -> bool:
    try:
        import stochastic_rs  # noqa: F401
        return True
    except ImportError:
        return False


_AVAILABLE = _check_available()


def monte_carlo_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    if not _AVAILABLE:
        return {"status": "error", "error": "stochastic-rs not installed (pip install stochastic-rs)"}

    from stochastic_rs import PyGbm, PyHeston, PySabr, PyOu, PyCir

    model_type = input_data.get("model_type", "gbm").lower()
    n_steps = int(input_data.get("n_steps", 252))
    n_paths = int(input_data.get("n_paths", 1000))
    x0 = float(input_data.get("spot", input_data.get("x0", 100.0)))
    t = float(input_data.get("t", 1.0))
    seed = int(input_data.get("seed", 42))
    mu = float(input_data.get("mu", 0.05))
    sigma = float(input_data.get("sigma", 0.2))

    models = {
        "gbm": lambda: PyGbm(mu=mu, sigma=sigma, n=n_steps, x0=x0, t=t, seed=seed),
        "heston": lambda: PyHeston(
            mu=mu,
            theta=float(input_data.get("theta", 0.04)),
            kappa=float(input_data.get("kappa", 2.0)),
            xi=float(input_data.get("xi", 0.3)),
            rho=float(input_data.get("rho", -0.7)),
            v0=float(input_data.get("v0", 0.04)),
            n=n_steps, x0=x0, t=t, seed=seed,
        ),
        "sabr": lambda: PySabr(
            alpha=float(input_data.get("alpha", 0.2)),
            beta=float(input_data.get("beta", 0.5)),
            rho=float(input_data.get("rho", -0.3)),
            nu=float(input_data.get("nu", 0.4)),
            n=n_steps, x0=x0, t=t, seed=seed,
        ),
        "ou": lambda: PyOu(
            mu=mu, sigma=sigma,
            theta=float(input_data.get("theta", 1.0)),
            n=n_steps, x0=x0, t=t, seed=seed,
        ),
        "cir": lambda: PyCir(
            mu=mu, sigma=sigma,
            theta=float(input_data.get("theta", 1.0)),
            n=n_steps, x0=x0, t=t, seed=seed,
        ),
    }

    model_cls = models.get(model_type)
    if model_cls is None:
        return {"status": "error", "error": f"Unknown model: {model_type}. Choose from: {list(models.keys())}"}

    try:
        model = model_cls()
        paths = model.sample_par(n_paths)
    except Exception as e:
        return {"status": "error", "error": f"Simulation failed: {e}"}

    if isinstance(paths, np.ndarray) and paths.ndim == 1:
        final_prices = paths
        paths_2d = paths.reshape(1, -1)
    else:
        final_prices = paths[:, -1] if paths.ndim == 2 else paths
        paths_2d = paths if paths.ndim == 2 else paths.reshape(1, -1)

    stats = {
        "mean_final": float(np.mean(final_prices)),
        "median_final": float(np.median(final_prices)),
        "std_final": float(np.std(final_prices)),
        "min_final": float(np.min(final_prices)),
        "max_final": float(np.max(final_prices)),
        "q05_final": float(np.percentile(final_prices, 5)),
        "q25_final": float(np.percentile(final_prices, 25)),
        "q75_final": float(np.percentile(final_prices, 75)),
        "q95_final": float(np.percentile(final_prices, 95)),
        "prob_above_strike": float(np.mean(final_prices >= x0)),
        "expected_value": float(np.mean(final_prices)),
    }

    if x0 > 0:
        returns = (final_prices - x0) / x0
        stats.update({
            "mean_return": float(np.mean(returns)),
            "std_return": float(np.std(returns)),
            "var_95": float(np.percentile(returns, 5)),
            "cvar_95": float(np.mean(returns[returns <= np.percentile(returns, 5)])),
        })

    return {
        "status": "ok",
        "agent": "monte_carlo",
        "model_type": model_type,
        "n_paths": n_paths,
        "n_steps": n_steps,
        "spot": x0,
        "time_horizon": t,
        "params": {k: float(v) for k, v in input_data.items() if k in {"mu", "sigma", "theta", "kappa", "xi", "rho", "v0", "alpha", "beta", "nu"}},
        "statistics": stats,
        "sample_path": paths_2d[0].tolist() if len(paths_2d) > 0 else [],
    }


def option_pricing_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    if not _AVAILABLE:
        return {"status": "error", "error": "stochastic-rs not installed (pip install stochastic-rs)"}

    from stochastic_rs import BSMPricer, HestonPricer, SabrPricer

    spot = float(input_data.get("spot", input_data.get("s", 100.0)))
    strike = float(input_data.get("strike", input_data.get("k", 100.0)))
    rate = float(input_data.get("rate", input_data.get("r", 0.05)))
    time = float(input_data.get("time", input_data.get("tau", 1.0)))
    option_type = input_data.get("option_type", "call")
    model = input_data.get("model", "bsm").lower()

    results = {}

    if model in ("bsm", "all"):
        vol = float(input_data.get("vol", input_data.get("v", 0.2)))
        bsm = BSMPricer(s=spot, v=vol, k=strike, r=rate, tau=time, option_type=option_type)
        bsm_price = float(bsm.price())
        results["bsm"] = {
            "price": bsm_price,
            "delta": float(bsm.delta()),
            "gamma": float(bsm.gamma()),
            "vega": float(bsm.vega()),
            "theta": float(bsm.theta()),
            "rho": float(bsm.rho()),
            "vanna": float(bsm.vanna()),
            "charm": float(bsm.charm()),
        }

    if model in ("heston", "all"):
        v0 = float(input_data.get("v0", 0.04))
        kappa = float(input_data.get("kappa", 2.0))
        theta = float(input_data.get("theta", 0.04))
        sigma = float(input_data.get("sigma", 0.3))
        rho = float(input_data.get("rho", -0.7))
        try:
            hp = HestonPricer(s=spot, v0=v0, k=strike, r=rate, kappa=kappa, theta=theta, sigma=sigma, rho=rho, tau=time)
            call_price, put_price = hp.call_put()
            target = call_price if option_type == "call" else put_price
            results["heston"] = {
                "call_price": float(call_price),
                "put_price": float(put_price),
                "price": float(target),
            }
        except Exception as e:
            results["heston"] = {"error": str(e)}

    if model in ("sabr", "all"):
        alpha = float(input_data.get("alpha", 0.2))
        beta = float(input_data.get("beta", 0.5))
        rho_sabr = float(input_data.get("rho", -0.3))
        nu = float(input_data.get("nu", 0.4))
        try:
            sabr_q = input_data.get("q", 0.0)
            sabr = SabrPricer(s=spot, k=strike, r=rate, alpha=alpha, beta=beta, nu=nu, rho=rho_sabr, tau=time, q=float(sabr_q))
            results["sabr"] = {"price": float(sabr.price())}
        except Exception as e:
            results["sabr"] = {"error": str(e)}

    return {
        "status": "ok",
        "agent": "option_pricing",
        "model": model,
        "spot": spot,
        "strike": strike,
        "rate": rate,
        "time": time,
        "option_type": option_type,
        "results": results,
    }


def risk_metrics_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    if not _AVAILABLE:
        return {"status": "error", "error": "stochastic-rs not installed (pip install stochastic-rs)"}

    from stochastic_rs import VaR, ExpectedShortfall, DrawdownStats, BipowerVariation, TailIndex

    prices = input_data.get("prices")
    returns = input_data.get("returns")

    if prices is None and returns is None:
        return {"status": "error", "error": "Either 'prices' or 'returns' is required"}

    if prices is not None:
        arr = np.asarray(prices, dtype=np.float64)
        if returns is None:
            returns_arr = np.diff(arr) / arr[:-1]
        else:
            returns_arr = np.asarray(returns, dtype=np.float64)
    else:
        returns_arr = np.asarray(returns, dtype=np.float64)
        arr = np.cumprod(1 + returns_arr)

    alpha = float(input_data.get("alpha", 0.05))

    result = {}

    if len(returns_arr) > 1:
        var_obj = VaR(returns_arr, alpha)
        result["var_95"] = float(var_obj.value)

        es_obj = ExpectedShortfall(returns_arr, alpha)
        result["cvar_95"] = float(es_obj.value)

        bv = BipowerVariation(returns_arr)
        result["bipower_variation"] = float(bv.bipower)

        try:
            ti = TailIndex(returns_arr, float(np.mean(returns_arr)), float(np.var(returns_arr)))
            result["tail_index"] = float(ti.value) if hasattr(ti, 'value') else float(str(ti))
        except Exception:
            pass

    if len(arr) > 1:
        dd = DrawdownStats(arr)
        result["max_drawdown"] = float(dd.max)
        result["avg_drawdown"] = float(dd.average)
        result["longest_drawdown_duration"] = int(dd.longest_duration)

        total_return = (arr[-1] - arr[0]) / arr[0]
        result["total_return"] = float(total_return)
        result["volatility"] = float(np.std(returns_arr) * np.sqrt(252))
        sharpe = (np.mean(returns_arr) * 252) / (np.std(returns_arr) * np.sqrt(252)) if np.std(returns_arr) > 0 else 0.0
        result["sharpe_ratio"] = float(sharpe)

    return {
        "status": "ok",
        "agent": "risk_metrics",
        "n_observations": len(returns_arr),
        "alpha": alpha,
        "metrics": result,
    }


ALL_AGENTS = {
    "monte-carlo": monte_carlo_agent,
    "option-pricing": option_pricing_agent,
    "risk-metrics": risk_metrics_agent,
}
