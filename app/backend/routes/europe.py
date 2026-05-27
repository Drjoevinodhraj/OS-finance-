from fastapi import APIRouter, Query
from typing import List, Optional, Dict

from app.backend.services.europe_service import europe_service

router = APIRouter(prefix="/api/europe", tags=["europe"])


@router.get("/markets")
async def list_european_markets():
    from src.europe.agents.market_data_agent import EUROPEAN_MARKETS
    return {
        "markets": [{"code": code, "name": name} for code, name in EUROPEAN_MARKETS.items()]
    }


@router.get("/price")
async def get_latest_price(symbol: str = Query(..., description="Stock symbol with exchange suffix, e.g. SAP.DE")):
    result = await europe_service.get_latest_prices([symbol])
    return result


@router.post("/prices")
async def get_latest_prices(symbols: List[str] = Query(..., description="Comma-separated stock symbols")):
    result = await europe_service.get_latest_prices(symbols)
    return result


@router.get("/market-data")
async def get_market_data(
    symbol: str = Query(...),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    interval: str = Query("1d")
):
    result = await europe_service.get_market_data([symbol], start_date, end_date, interval)
    return result


@router.post("/market-data/batch")
async def get_market_data_batch(body: dict):
    symbols = body.get("symbols", [])
    start_date = body.get("start_date")
    end_date = body.get("end_date")
    interval = body.get("interval", "1d")
    result = await europe_service.get_market_data(symbols, start_date, end_date, interval)
    return result


@router.get("/technical")
async def get_technical_analysis(
    symbol: str = Query(...),
    period: int = Query(200),
    indicators: Optional[str] = Query(None, description="Comma-separated list of indicators")
):
    indicator_list = indicators.split(",") if indicators else None
    result = await europe_service.get_technical_analysis(symbol, indicator_list, period)
    return result


@router.post("/risk")
async def get_risk_assessment(body: dict):
    portfolio = body.get("portfolio", {})
    benchmark = body.get("benchmark", "^STOXX50E")
    period = body.get("period", 365)
    result = await europe_service.get_risk_assessment(portfolio, benchmark, period)
    return result


@router.get("/sentiment")
async def get_news_sentiment(
    symbol: str = Query(...),
    days: int = Query(7)
):
    result = await europe_service.get_news_sentiment(symbol, days)
    return result


@router.get("/ai-analysis")
async def get_ai_analysis(symbol: str = Query(...)):
    result = await europe_service.get_ai_analysis(symbol)
    return result


@router.get("/popular")
async def get_popular_european_stocks():
    popular = [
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
        {"symbol": "Bayerische Motoren Werke AG (BMW.DE)", "name": "BMW", "exchange": "Xetra", "sector": "Automotive"},
        {"symbol": "ROG.SW", "name": "Roche Holding AG", "exchange": "SIX Swiss Exchange", "sector": "Pharma"},
    ]
    return {"stocks": popular}
