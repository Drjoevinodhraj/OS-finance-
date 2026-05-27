"""Options Lab API — Black-Scholes pricing, Greeks, and strategy analysis."""

from __future__ import annotations

import logging
import math
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from scipy.stats import norm

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/options", tags=["options"])


class OptionPriceRequest(BaseModel):
    spot: float = 100.0
    strike: float = 100.0
    time: float = 1.0
    rate: float = 0.05
    vol: float = 0.2
    option_type: str = "call"


class GreeksRequest(BaseModel):
    spot: float = 100.0
    strike: float = 100.0
    time: float = 1.0
    rate: float = 0.05
    vol: float = 0.2
    option_type: str = "call"


class StrategyRequest(BaseModel):
    spot: float = 100.0
    time: float = 1.0
    rate: float = 0.05
    vol: float = 0.2


def _d1(spot: float, strike: float, time: float, rate: float, vol: float) -> float:
    return (math.log(spot / strike) + (rate + 0.5 * vol * vol) * time) / max(vol * math.sqrt(time), 1e-10)


def _black_scholes(spot: float, strike: float, time: float, rate: float, vol: float, option_type: str) -> dict[str, float]:
    d1 = _d1(spot, strike, time, rate, vol)
    d2 = d1 - vol * math.sqrt(time)
    if option_type == "call":
        price = spot * norm.cdf(d1) - strike * math.exp(-rate * time) * norm.cdf(d2)
        delta = norm.cdf(d1)
    else:
        price = strike * math.exp(-rate * time) * norm.cdf(-d2) - spot * norm.cdf(-d1)
        delta = -norm.cdf(-d1)
    gamma = norm.pdf(d1) / (spot * vol * math.sqrt(time))
    vega = spot * norm.pdf(d1) * math.sqrt(time)
    theta = (-spot * norm.pdf(d1) * vol / (2 * math.sqrt(time))
             - rate * strike * math.exp(-rate * time) * norm.cdf(d2 if option_type == "call" else -d2)
             + (0 if option_type == "call" else rate * strike * math.exp(-rate * time) * norm.cdf(-d2)))
    rho = strike * time * math.exp(-rate * time) * norm.cdf(d2 if option_type == "call" else -d2)

    intrinsic = max(spot - strike, 0) if option_type == "call" else max(strike - spot, 0)
    time_value = price - intrinsic

    return {
        "price": round(price, 4),
        "delta": round(delta, 4),
        "gamma": round(gamma, 4),
        "vega": round(vega, 4),
        "theta": round(theta, 4),
        "rho": round(rho, 4),
        "intrinsic_value": round(intrinsic, 4),
        "time_value": round(max(time_value, 0), 4),
        "d1": round(d1, 4),
        "d2": round(d2, 4),
    }


@router.post("/price")
async def price_option(request: OptionPriceRequest):
    """Calculate Black-Scholes option price and Greeks."""
    try:
        result = _black_scholes(
            request.spot, request.strike, request.time,
            request.rate, request.vol, request.option_type,
        )
        return {
            "spot": request.spot,
            "strike": request.strike,
            "time": request.time,
            "rate": request.rate,
            "vol": request.vol,
            "option_type": request.option_type,
            **result,
        }
    except Exception as e:
        logger.exception("Option pricing failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/greeks")
async def compute_greeks(request: GreeksRequest):
    """Compute option Greeks with sensitivity analysis."""
    try:
        base = _black_scholes(
            request.spot, request.strike, request.time,
            request.rate, request.vol, request.option_type,
        )

        # Sensitivity: price at different spot prices
        spots = [request.spot * (1 + s) for s in [-0.2, -0.1, -0.05, 0, 0.05, 0.1, 0.2]]
        price_curve = [
            _black_scholes(s, request.strike, request.time, request.rate, request.vol, request.option_type)["price"]
            for s in spots
        ]

        # Sensitivity: price at different vols
        vols = [max(0.05, request.vol * (1 + s)) for s in [-0.5, -0.25, -0.1, 0, 0.1, 0.25, 0.5]]
        vol_curve = [
            _black_scholes(request.spot, request.strike, request.time, request.rate, v, request.option_type)["price"]
            for v in vols
        ]

        return {
            "base": base,
            "sensitivity": {
                "spot": {"values": spots, "prices": price_curve},
                "volatility": {"values": vols, "prices": vol_curve},
            },
        }
    except Exception as e:
        logger.exception("Greeks computation failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/strategies")
async def analyze_strategies(request: StrategyRequest):
    """Compare common option strategies."""
    try:
        spot = request.spot
        strategies = {}

        # Long Call
        call = _black_scholes(spot, spot, request.time, request.rate, request.vol, "call")
        strategies["long_call"] = {
            "name": "Long Call",
            "description": "Buy a call option — bullish, unlimited upside, limited downside",
            "premium": call["price"],
            "break_even": round(spot + call["price"], 2),
            "max_profit": "Unlimited",
            "max_loss": round(call["price"], 2),
            "delta": call["delta"],
            "theta": call["theta"],
        }

        # Long Put
        put = _black_scholes(spot, spot, request.time, request.rate, request.vol, "put")
        strategies["long_put"] = {
            "name": "Long Put",
            "description": "Buy a put option — bearish, limited downside, magnified upside",
            "premium": put["price"],
            "break_even": round(spot - put["price"], 2),
            "max_profit": round(spot - put["price"], 2),
            "max_loss": round(put["price"], 2),
            "delta": put["delta"],
            "theta": put["theta"],
        }

        # Covered Call
        strategies["covered_call"] = {
            "name": "Covered Call",
            "description": "Hold stock + sell call — neutral/bullish, income generation",
            "premium": round(call["price"], 2),
            "break_even": round(spot - call["price"], 2),
            "max_profit": round(call["price"], 2),
            "max_loss": round(spot - call["price"], 2),
            "delta": round(call["delta"] - 1, 4),
            "theta": round(-call["theta"], 4),
        }

        # Protective Put
        strategies["protective_put"] = {
            "name": "Protective Put",
            "description": "Hold stock + buy put — insurance against downside",
            "premium": round(put["price"], 2),
            "break_even": round(spot + put["price"], 2),
            "max_profit": "Unlimited",
            "max_loss": round(put["price"], 2),
            "delta": round(1 + put["delta"], 4),
            "theta": round(put["theta"], 4),
        }

        # Straddle (at-the-money)
        straddle_cost = round(call["price"] + put["price"], 2)
        strategies["straddle"] = {
            "name": "Straddle",
            "description": "Buy call + put at same strike — volatility play, profits from big moves",
            "premium": straddle_cost,
            "break_even_upper": round(spot + straddle_cost, 2),
            "break_even_lower": round(spot - straddle_cost, 2),
            "max_profit": "Unlimited",
            "max_loss": straddle_cost,
        }

        # Strangle
        otm_call = _black_scholes(spot, spot * 1.1, request.time, request.rate, request.vol, "call")
        otm_put = _black_scholes(spot, spot * 0.9, request.time, request.rate, request.vol, "put")
        strangle_cost = round(otm_call["price"] + otm_put["price"], 2)
        strategies["strangle"] = {
            "name": "Strangle",
            "description": "Buy OTM call + OTM put — cheap volatility play, needs bigger move",
            "premium": strangle_cost,
            "break_even_upper": round(spot * 1.1 + strangle_cost, 2),
            "break_even_lower": round(spot * 0.9 - strangle_cost, 2),
            "max_profit": "Unlimited",
            "max_loss": strangle_cost,
        }

        return {"spot": spot, "strategies": strategies}
    except Exception as e:
        logger.exception("Strategy analysis failed")
        raise HTTPException(status_code=500, detail=str(e))
