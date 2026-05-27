from typing import Dict, Any, List, Optional
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import asyncio
import logging
from pydantic import BaseModel, Field

from src.europe.agents.base_agent import BaseAgent, AgentState

EUROPEAN_MARKETS = {
    "DE": "Xetra (Frankfurt)",
    "PA": "Euronext Paris",
    "L": "London Stock Exchange",
    "MI": "Borsa Italiana (Milan)",
    "MC": "Bolsa de Madrid",
    "ST": "Stockholm",
    "CO": "Copenhagen",
    "HE": "Helsinki",
    "AS": "Euronext Amsterdam",
    "BR": "Euronext Brussels",
    "SW": "SIX Swiss Exchange",
    "VI": "Vienna",
    "IR": "Irish Exchange",
    "LS": "Euronext Lisbon",
}

EUROPEAN_SUFFIXES = [f".{s}" for s in EUROPEAN_MARKETS.keys()]

class MarketDataState(AgentState):
    cached_data: Dict[str, Any] = Field(default_factory=dict)
    data_sources: List[str] = Field(default_factory=lambda: ["yahoo_finance"])
    last_cache_update: Optional[datetime] = None
    cache_duration: int = 3600

class MarketDataAgent(BaseAgent):
    def __init__(self, agent_id: str = "market_data_agent"):
        super().__init__(agent_id, "market_data")
        self.state = MarketDataState(agent_id=agent_id, agent_type="market_data")
        self.logger = logging.getLogger(__name__)

    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        self.update_status("running")
        try:
            symbols = input_data.get("symbols", [])
            start_date = input_data.get("start_date")
            end_date = input_data.get("end_date")
            interval = input_data.get("interval", "1d")

            results = {}
            for symbol in symbols:
                self.state.add_message("system", f"Fetching data for {symbol}")
                data = await self.fetch_market_data(symbol, start_date, end_date, interval)
                results[symbol] = data

            self.update_status("idle")
            return {"status": "success", "data": results}
        except Exception as e:
            self.logger.error(f"Error in market data agent: {str(e)}")
            self.update_status("error")
            self.state.add_message("system", f"Error: {str(e)}")
            return {"status": "error", "message": str(e)}

    async def process(self, query: str) -> Dict[str, Any]:
        self.update_status("processing")
        self.state.add_message("user", query)
        words = query.split()
        symbols = [word.upper() for word in words if word.isupper() and len(word) <= 5]
        if not symbols:
            response = {"status": "error", "message": "No stock symbol found in query"}
        else:
            results = {}
            for symbol in symbols:
                data = await self.get_latest_price(symbol)
                results[symbol] = data
            response = {"status": "success", "data": results}
        self.state.add_message("assistant", response)
        self.update_status("idle")
        return response

    def _detect_european_market(self, symbol: str) -> Optional[str]:
        for suffix in EUROPEAN_SUFFIXES:
            if symbol.upper().endswith(suffix):
                return suffix[1:]
        return None

    def _market_for_symbol(self, symbol: str) -> str:
        if any(symbol.upper().endswith(suffix) for suffix in EUROPEAN_SUFFIXES):
            return "EU"
        return "US"

    async def fetch_market_data(self, symbol: str, start_date: str = None, end_date: str = None, interval: str = "1d", market: str = "US") -> Dict[str, Any]:
        cache_key = f"{symbol}_{start_date}_{end_date}_{interval}"
        if (cache_key in self.state.cached_data and
            self.state.last_cache_update and
            (datetime.now() - self.state.last_cache_update).total_seconds() < self.state.cache_duration):
            return self.state.cached_data[cache_key]

        try:
            if not start_date:
                start_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
            if not end_date:
                end_date = datetime.now().strftime("%Y-%m-%d")

            ticker = yf.Ticker(symbol)
            info = ticker.info
            hist = ticker.history(start=start_date, end=end_date, interval=interval)

            if hist.empty:
                return {"symbol": symbol, "error": f"No historical data available for {symbol}"}

            hist_dict = hist.reset_index().to_dict(orient="records")

            detected_market = self._detect_european_market(symbol)
            exchange_name = EUROPEAN_MARKETS.get(detected_market, info.get("exchange", ""))
            currency = info.get("currency", detected_market and "EUR" or "USD")

            result = {
                "symbol": symbol,
                "company_name": info.get("shortName", info.get("longName", "")),
                "exchange": exchange_name,
                "currency": currency,
                "market": detected_market or "US",
                "historical_data": hist_dict,
                "current_price": info.get("currentPrice", info.get("regularMarketPrice")),
                "market_cap": info.get("marketCap"),
                "pe_ratio": info.get("trailingPE"),
                "dividend_yield": info.get("dividendYield") * 100 if info.get("dividendYield") else None,
                "52_week_high": info.get("fiftyTwoWeekHigh"),
                "52_week_low": info.get("fiftyTwoWeekLow"),
                "timestamp": datetime.now().isoformat()
            }

            self.state.cached_data[cache_key] = result
            self.state.last_cache_update = datetime.now()
            return result

        except Exception as e:
            self.logger.error(f"Error fetching market data for {symbol}: {str(e)}")
            return {"symbol": symbol, "error": str(e)}

    async def get_latest_price(self, symbol: str) -> Dict[str, Any]:
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            current_price = info.get("currentPrice") or info.get("regularMarketPrice")
            if current_price is None:
                return {"symbol": symbol, "error": f"No price data available for {symbol}"}

            detected_market = self._detect_european_market(symbol)
            exchange_name = EUROPEAN_MARKETS.get(detected_market, info.get("exchange", ""))
            currency = info.get("currency", detected_market and "EUR" or "USD")

            return {
                "symbol": symbol,
                "company_name": info.get("shortName", info.get("longName", "")),
                "exchange": exchange_name,
                "currency": currency,
                "market": detected_market or "US",
                "current_price": current_price,
                "change": info.get("regularMarketChange"),
                "change_percent": info.get("regularMarketChangePercent"),
                "volume": info.get("regularMarketVolume"),
                "market_cap": info.get("marketCap"),
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            self.logger.error(f"Error getting latest price for {symbol}: {str(e)}")
            return {"symbol": symbol, "error": str(e)}

    def clear_cache(self):
        self.state.cached_data = {}
        self.state.last_cache_update = None
