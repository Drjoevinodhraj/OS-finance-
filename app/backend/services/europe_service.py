import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from src.europe.agents.market_data_agent import MarketDataAgent
from src.europe.agents.technical_analysis_agent import TechnicalAnalysisAgent
from src.europe.agents.risk_assessment_agent import RiskAssessmentAgent
from src.europe.agents.news_sentiment_agent import NewsSentimentAgent
from src.europe.agents.ai_analysis_agent import AIAnalysisAgent, StockData, TechnicalIndicators

logger = logging.getLogger(__name__)


class EuropeService:
    def __init__(self):
        self.market_data_agent = MarketDataAgent()
        self.technical_analysis_agent = TechnicalAnalysisAgent(market_data_agent=self.market_data_agent)
        self.risk_assessment_agent = RiskAssessmentAgent(market_data_agent=self.market_data_agent)
        self.news_sentiment_agent = NewsSentimentAgent()
        self.ai_analysis_agent = AIAnalysisAgent()

    async def get_market_data(self, symbols: List[str], start_date: str = None, end_date: str = None,
                               interval: str = "1d") -> Dict[str, Any]:
        return await self.market_data_agent.run({
            "symbols": symbols,
            "start_date": start_date,
            "end_date": end_date,
            "interval": interval
        })

    async def get_latest_prices(self, symbols: List[str]) -> Dict[str, Any]:
        results = {}
        for symbol in symbols:
            results[symbol] = await self.market_data_agent.get_latest_price(symbol)
        return {"status": "success", "data": results}

    async def get_technical_analysis(self, symbol: str, indicators: List[str] = None,
                                      period: int = 200) -> Dict[str, Any]:
        return await self.technical_analysis_agent.run({
            "symbol": symbol,
            "indicators": indicators,
            "period": period
        })

    async def get_risk_assessment(self, portfolio: Dict[str, float], benchmark: str = "^STOXX50E",
                                   period: int = 365) -> Dict[str, Any]:
        return await self.risk_assessment_agent.run({
            "portfolio": portfolio,
            "benchmark": benchmark,
            "period": period
        })

    async def get_news_sentiment(self, symbol: str, days: int = 7) -> Dict[str, Any]:
        return await self.news_sentiment_agent.run({
            "query": symbol,
            "symbols": [symbol],
            "days": days
        })

    async def get_ai_analysis(self, symbol: str) -> Dict[str, Any]:
        market_data = await self.market_data_agent.fetch_market_data(symbol)
        if "error" in market_data:
            return {"status": "error", "message": market_data["error"]}

        hist = market_data.get("historical_data", [])
        if not hist:
            return {"status": "error", "message": "No historical data"}

        prices = [h.get("Close") or h.get("close", 0) for h in hist]
        volumes = [h.get("Volume") or h.get("volume", 0) for h in hist]
        highs = [h.get("High") or h.get("high", 0) for h in hist]
        lows = [h.get("Low") or h.get("low", 0) for h in hist]

        if not prices:
            return {"status": "error", "message": "No price data"}

        current_price = market_data.get("current_price") or prices[-1]
        prev_close = prices[-2] if len(prices) > 1 else current_price
        price_change = current_price - prev_close
        price_change_pct = (price_change / prev_close) * 100 if prev_close else 0
        day_high = max(highs[-5:]) if len(highs) >= 5 else current_price * 1.02
        day_low = min(lows[-5:]) if len(lows) >= 5 else current_price * 0.98
        wk_high = max(highs)
        wk_low = min(lows)
        avg_volume = sum(volumes[-20:]) / max(len(volumes[-20:]), 1) if len(volumes) >= 20 else sum(volumes) / max(len(volumes), 1)

        import numpy as np
        import pandas as pd
        import ta as ta_lib
        prices_arr = np.array(prices)
        sma20 = float(np.mean(prices_arr[-20:])) if len(prices) >= 20 else current_price
        sma50 = float(np.mean(prices_arr[-50:])) if len(prices) >= 50 else current_price

        rsi_val = float(ta_lib.momentum.RSIIndicator(pd.Series(prices), window=14).rsi().iloc[-1]) if len(prices) >= 15 else 50
        macd = ta_lib.trend.MACD(pd.Series(prices))
        macd_line = float(macd.macd().iloc[-1]) if len(prices) >= 26 else 0
        macd_signal = float(macd.macd_signal().iloc[-1]) if len(prices) >= 26 else 0
        macd_hist = float(macd.macd_diff().iloc[-1]) if len(prices) >= 26 else 0

        bb = ta_lib.volatility.BollingerBands(pd.Series(prices))
        bb_upper = float(bb.bollinger_hband().iloc[-1]) if len(prices) >= 20 else current_price * 1.05
        bb_middle = float(bb.bollinger_mavg().iloc[-1]) if len(prices) >= 20 else current_price
        bb_lower = float(bb.bollinger_lband().iloc[-1]) if len(prices) >= 20 else current_price * 0.95

        vol_current = volumes[-1] if volumes else 0
        vol_avg_20 = avg_volume
        vol_trend = "increasing" if len(volumes) >= 5 and sum(volumes[-5:]) > sum(volumes[-10:-5]) else "decreasing"

        support = min(lows[-10:]) if len(lows) >= 10 else current_price * 0.97
        resistance = max(highs[-10:]) if len(highs) >= 10 else current_price * 1.03

        stock_data = StockData(
            symbol=symbol,
            current_price=current_price,
            price_change=price_change,
            price_change_percent=price_change_pct,
            volume=int(vol_current),
            market_cap=market_data.get("market_cap") and f"{market_data['market_cap']:,}",
            day_range={"low": day_low, "high": day_high},
            week_52_range={"low": wk_low, "high": wk_high},
            market=market_data.get("market", "EU"),
            currency=market_data.get("currency", "EUR")
        )

        technical_indicators = TechnicalIndicators(
            rsi=rsi_val,
            macd={"macd": macd_line, "signal": macd_signal, "histogram": macd_hist},
            bollinger_bands={"upper": bb_upper, "middle": bb_middle, "lower": bb_lower},
            moving_averages={"sma20": sma20, "sma50": sma50},
            volume_analysis={"current_volume": vol_current, "avg_volume": vol_avg_20, "volume_trend": vol_trend},
            support_resistance={"support": support, "resistance": resistance}
        )

        analysis = await self.ai_analysis_agent.analyze_stock_comprehensive(stock_data, technical_indicators, "6M")

        return {
            "status": "success",
            "data": {
                "stock_data": {
                    "symbol": stock_data.symbol,
                    "current_price": stock_data.current_price,
                    "price_change": stock_data.price_change,
                    "price_change_percent": stock_data.price_change_percent,
                    "volume": stock_data.volume,
                    "market_cap": stock_data.market_cap,
                    "day_range": stock_data.day_range,
                    "week_52_range": stock_data.week_52_range,
                    "currency": stock_data.currency,
                    "company_name": market_data.get("company_name", ""),
                    "exchange": market_data.get("exchange", "")
                },
                "analysis": analysis
            }
        }


europe_service = EuropeService()
