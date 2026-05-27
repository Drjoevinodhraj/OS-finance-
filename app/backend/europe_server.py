"""Standalone FastAPI server for European Markets module only.
Start with: uvicorn app.backend.europe_server:app --port 8001
"""
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import math
from typing import List, Optional

from app.backend.services.europe_service import europe_service
from src.europe.agents.market_data_agent import EUROPEAN_MARKETS

app = FastAPI(title="QuantWise European Markets", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/europe/markets")
async def list_markets():
    return {"markets": [{"code": code, "name": name} for code, name in EUROPEAN_MARKETS.items()]}


@app.get("/api/europe/price")
async def get_price(symbol: str = Query(...)):
    result = await europe_service.get_latest_prices([symbol])
    return result


@app.post("/api/europe/prices")
async def get_prices(body: dict):
    symbols = body.get("symbols", [])
    result = await europe_service.get_latest_prices(symbols)
    return result


@app.get("/api/europe/market-data")
async def get_market_data(
    symbol: str = Query(...),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    interval: str = Query("1d"),
):
    result = await europe_service.get_market_data([symbol], start_date, end_date, interval)
    return result


def _clean_nan(obj):
    if isinstance(obj, dict):
        return {k: _clean_nan(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean_nan(v) for v in obj]
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    return obj


@app.get("/api/europe/technical")
async def get_technical(
    symbol: str = Query(...),
    period: int = Query(200),
    indicators: Optional[str] = Query(None),
):
    indicator_list = indicators.split(",") if indicators else None
    result = await europe_service.get_technical_analysis(symbol, indicator_list, period)
    return _clean_nan(result)


@app.post("/api/europe/risk")
async def get_risk(body: dict):
    portfolio = body.get("portfolio", {})
    benchmark = body.get("benchmark", "^STOXX50E")
    period = body.get("period", 365)
    result = await europe_service.get_risk_assessment(portfolio, benchmark, period)
    return result


@app.get("/api/europe/sentiment")
async def get_sentiment(symbol: str = Query(...), days: int = Query(7)):
    result = await europe_service.get_news_sentiment(symbol, days)
    return result


@app.get("/api/europe/ai-analysis")
async def get_ai_analysis(symbol: str = Query(...)):
    result = await europe_service.get_ai_analysis(symbol)
    return result


@app.get("/api/europe/popular")
async def get_popular():
    stocks = [
        {"symbol": "SAP.DE", "name": "SAP SE", "exchange": "Xetra", "sector": "Technology"},
        {"symbol": "MC.PA", "name": "LVMH Moët Hennessy", "exchange": "Euronext Paris", "sector": "Luxury Goods"},
        {"symbol": "AZN.L", "name": "AstraZeneca PLC", "exchange": "London Stock Exchange", "sector": "Pharma"},
        {"symbol": "NOVO-B.CO", "name": "Novo Nordisk A/S", "exchange": "Copenhagen", "sector": "Pharma"},
        {"symbol": "SIE.DE", "name": "Siemens AG", "exchange": "Xetra", "sector": "Industrial"},
        {"symbol": "SAN.MC", "name": "Banco Santander", "exchange": "Bolsa de Madrid", "sector": "Banking"},
        {"symbol": "TTE.PA", "name": "TotalEnergies SE", "exchange": "Euronext Paris", "sector": "Energy"},
        {"symbol": "HSBA.L", "name": "HSBC Holdings", "exchange": "London Stock Exchange", "sector": "Banking"},
        {"symbol": "RMS.PA", "name": "Hermès International", "exchange": "Euronext Paris", "sector": "Luxury Goods"},
        {"symbol": "ALV.DE", "name": "Allianz SE", "exchange": "Xetra", "sector": "Insurance"},
        {"symbol": "BMW.DE", "name": "BMW", "exchange": "Xetra", "sector": "Automotive"},
        {"symbol": "ROG.SW", "name": "Roche Holding AG", "exchange": "SIX Swiss Exchange", "sector": "Pharma"},
    ]
    return {"stocks": stocks}
