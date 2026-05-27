from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import asyncio
import logging
import ta
from pydantic import BaseModel, Field

from src.europe.agents.base_agent import BaseAgent, AgentState
from src.europe.agents.market_data_agent import MarketDataAgent
from src.europe.utils.advanced_indicators import (
    calculate_all_indicators, calculate_bollinger_bands, calculate_ichimoku_cloud,
    calculate_atr, calculate_stochastic, calculate_parabolic_sar, calculate_fibonacci_levels,
    detect_head_and_shoulders, detect_double_top_bottom, detect_cup_and_handle, detect_flag_pennant
)


class TechnicalAnalysisState(AgentState):
    cached_analysis: Dict[str, Any] = Field(default_factory=dict)
    indicators: List[str] = Field(default_factory=lambda: [
        "sma", "ema", "rsi", "macd", "bollinger", "ichimoku", "atr",
        "stochastic", "psar", "fibonacci", "patterns"
    ])
    last_cache_update: Optional[datetime] = None
    cache_duration: int = 3600


class TechnicalAnalysisAgent(BaseAgent):
    def __init__(self, agent_id: str = "technical_analysis_agent", market_data_agent: MarketDataAgent = None):
        super().__init__(agent_id, "technical_analysis")
        self.state = TechnicalAnalysisState(agent_id=agent_id, agent_type="technical_analysis")
        self.logger = logging.getLogger(__name__)
        self.market_data_agent = market_data_agent or MarketDataAgent()

    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        self.update_status("running")
        try:
            symbol = input_data.get("symbol", "")
            indicators = input_data.get("indicators", self.state.indicators)
            interval = input_data.get("interval", "1d")
            period = input_data.get("period", 100)

            if not symbol:
                raise ValueError("Symbol is required")

            self.state.add_message("system", f"Fetching market data for {symbol}")
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=period)).strftime("%Y-%m-%d")

            market_data = await self.market_data_agent.fetch_market_data(symbol, start_date, end_date, interval)
            if "error" in market_data:
                raise ValueError(f"Error fetching market data: {market_data['error']}")

            historical_data = market_data.get("historical_data", [])
            if not historical_data:
                raise ValueError("No historical data available")

            df = pd.DataFrame(historical_data)
            if "Date" in df.columns:
                df["Date"] = pd.to_datetime(df["Date"])

            self.state.add_message("system", "Performing technical analysis")
            if any(ind in indicators for ind in ["patterns", "ichimoku", "fibonacci"]):
                if len(df) < 60:
                    self.state.add_message("system", "Warning: Limited data available for pattern detection")

            analysis_results = await self.analyze_data(df, indicators)

            patterns = {}
            if "patterns" in indicators:
                self.state.add_message("system", "Detecting chart patterns")
                patterns = await self.detect_patterns(df)

            self.state.add_message("system", "Generating signals")
            signals = await self.generate_signals(df, analysis_results)

            result = {
                "symbol": symbol,
                "analysis_date": datetime.now().isoformat(),
                "indicators": analysis_results,
                "patterns": patterns,
                "signals": signals
            }

            cache_key = f"{symbol}_{interval}_{period}"
            self.state.cached_analysis[cache_key] = result
            self.state.last_cache_update = datetime.now()

            self.update_status("idle")
            return {"status": "success", "data": result}

        except Exception as e:
            self.logger.error(f"Error in technical analysis agent: {str(e)}")
            self.update_status("error")
            self.state.add_message("system", f"Error: {str(e)}")
            return {"status": "error", "message": str(e)}

    async def process(self, query: str) -> Dict[str, Any]:
        self.update_status("processing")
        self.state.add_message("user", query)
        import re
        symbols = re.findall(r'\b[A-Z]{1,5}\b', query.upper())
        symbol = symbols[0] if symbols else None
        if not symbol:
            response = {"status": "error", "message": "No stock symbol found in query"}
        else:
            response = await self.run({"symbol": symbol, "indicators": ["sma", "ema", "rsi", "macd", "bollinger"], "period": 100})
        self.state.add_message("assistant", response)
        self.update_status("idle")
        return response

    async def analyze_data(self, df: pd.DataFrame, indicators: List[str]) -> Dict[str, Any]:
        results = {}
        required_columns = ["Open", "High", "Low", "Close", "Volume"]
        for col in required_columns:
            if col not in df.columns:
                lower_col = col.lower()
                if lower_col in df.columns:
                    df[col] = df[lower_col]
                else:
                    raise ValueError(f"Required column {col} not found in data")

        if "sma" in indicators:
            results["sma"] = {
                "sma_20": float(df["Close"].rolling(window=20).mean().iloc[-1]),
                "sma_50": float(df["Close"].rolling(window=50).mean().iloc[-1]),
                "sma_200": float(df["Close"].rolling(window=200).mean().iloc[-1])
            }
        if "ema" in indicators:
            results["ema"] = {
                "ema_12": float(df["Close"].ewm(span=12, adjust=False).mean().iloc[-1]),
                "ema_26": float(df["Close"].ewm(span=26, adjust=False).mean().iloc[-1]),
                "ema_50": float(df["Close"].ewm(span=50, adjust=False).mean().iloc[-1])
            }
        if "rsi" in indicators:
            rsi = ta.momentum.RSIIndicator(df["Close"], window=14)
            results["rsi"] = {"rsi_14": float(rsi.rsi().iloc[-1])}
        if "macd" in indicators:
            macd = ta.trend.MACD(df["Close"])
            results["macd"] = {
                "macd_line": float(macd.macd().iloc[-1]),
                "signal_line": float(macd.macd_signal().iloc[-1]),
                "histogram": float(macd.macd_diff().iloc[-1])
            }
        if "bollinger" in indicators:
            temp_df = calculate_bollinger_bands(df.copy())
            results["bollinger"] = {
                "upper_band": float(temp_df['bb_high'].iloc[-1]),
                "middle_band": float(temp_df['bb_mid'].iloc[-1]),
                "lower_band": float(temp_df['bb_low'].iloc[-1]),
                "width": float(temp_df['bb_width'].iloc[-1]),
                "percent_b": float(temp_df['bb_pct_b'].iloc[-1])
            }
        if "ichimoku" in indicators:
            temp_df = calculate_ichimoku_cloud(df.copy())
            results["ichimoku"] = {
                "tenkan_sen": float(temp_df['ichimoku_conversion_line'].iloc[-1]),
                "kijun_sen": float(temp_df['ichimoku_base_line'].iloc[-1]),
                "senkou_span_a": float(temp_df['ichimoku_a'].iloc[-1]),
                "senkou_span_b": float(temp_df['ichimoku_b'].iloc[-1]),
                "chikou_span": float(temp_df['ichimoku_lagging_line'].iloc[-26]) if len(temp_df) > 26 else None
            }
        if "atr" in indicators:
            temp_df = calculate_atr(df.copy())
            results["atr"] = {"atr_14": float(temp_df['atr'].iloc[-1])}
        if "stochastic" in indicators:
            temp_df = calculate_stochastic(df.copy())
            results["stochastic"] = {
                "k_value": float(temp_df['stoch_k'].iloc[-1]),
                "d_value": float(temp_df['stoch_d'].iloc[-1])
            }
        if "psar" in indicators:
            temp_df = calculate_parabolic_sar(df.copy())
            results["psar"] = {
                "psar_value": float(temp_df['psar'].iloc[-1]),
                "trend": "Uptrend" if temp_df['psar_up_indicator'].iloc[-1] else "Downtrend"
            }
        if "fibonacci" in indicators:
            results["fibonacci"] = calculate_fibonacci_levels(df)
        if "support_resistance" in indicators:
            support, resistance = self._calculate_support_resistance(df)
            results["support_resistance"] = {"support_levels": support, "resistance_levels": resistance}
        return results

    async def detect_patterns(self, df: pd.DataFrame) -> Dict[str, Any]:
        patterns = {}
        h_and_s = detect_head_and_shoulders(df)
        if h_and_s.get("detected", False):
            patterns["head_and_shoulders"] = h_and_s
        double_pattern = detect_double_top_bottom(df)
        if double_pattern.get("detected", False):
            patterns["double_pattern"] = double_pattern
        cup_handle = detect_cup_and_handle(df)
        if cup_handle.get("detected", False):
            patterns["cup_and_handle"] = cup_handle
        flag_pennant = detect_flag_pennant(df)
        if flag_pennant.get("detected", False):
            patterns["flag_pennant"] = flag_pennant
        detected_patterns = [k for k, v in patterns.items() if v.get("detected", False)]
        patterns["summary"] = {"detected_count": len(detected_patterns), "detected_patterns": detected_patterns}
        return patterns

    async def generate_signals(self, df: pd.DataFrame, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        signals = {}
        current_price = float(df["Close"].iloc[-1])

        if "sma" in analysis_results and "ema" in analysis_results:
            sma_20 = analysis_results["sma"]["sma_20"]
            sma_50 = analysis_results["sma"]["sma_50"]
            sma_200 = analysis_results["sma"].get("sma_200", sma_50)
            ema_12 = analysis_results["ema"]["ema_12"]
            ema_26 = analysis_results["ema"]["ema_26"]
            golden_cross = sma_50 > sma_200 and sma_50 < sma_200 * 1.01
            death_cross = sma_50 < sma_200 and sma_50 > sma_200 * 0.99
            ema_crossover_bullish = ema_12 > ema_26 and ema_12 < ema_26 * 1.01
            ema_crossover_bearish = ema_12 < ema_26 and ema_12 > ema_26 * 0.99
            price_above_ma50 = current_price > sma_50
            price_above_ma200 = current_price > sma_200
            signals["moving_averages"] = {
                "golden_cross": golden_cross, "death_cross": death_cross,
                "ema_crossover_bullish": ema_crossover_bullish, "ema_crossover_bearish": ema_crossover_bearish,
                "price_above_ma50": price_above_ma50, "price_above_ma200": price_above_ma200,
                "trend": "Bullish" if price_above_ma50 and price_above_ma200 else
                         "Bearish" if not price_above_ma50 and not price_above_ma200 else "Mixed"
            }

        if "rsi" in analysis_results:
            rsi_14 = analysis_results["rsi"]["rsi_14"]
            signals["rsi"] = {
                "value": rsi_14, "overbought": rsi_14 > 70, "oversold": rsi_14 < 30,
                "signal": "Sell" if rsi_14 > 70 else "Buy" if rsi_14 < 30 else "Neutral"
            }

        if "macd" in analysis_results:
            macd_line = analysis_results["macd"]["macd_line"]
            signal_line = analysis_results["macd"]["signal_line"]
            histogram = analysis_results["macd"]["histogram"]
            macd_crossover_bullish = macd_line > signal_line and macd_line < signal_line * 1.1
            macd_crossover_bearish = macd_line < signal_line and macd_line > signal_line * 0.9
            signals["macd"] = {
                "histogram_positive": histogram > 0, "macd_above_signal": macd_line > signal_line,
                "crossover_bullish": macd_crossover_bullish, "crossover_bearish": macd_crossover_bearish,
                "signal": "Buy" if macd_line > signal_line else "Sell"
            }

        if "bollinger" in analysis_results:
            upper_band = analysis_results["bollinger"]["upper_band"]
            lower_band = analysis_results["bollinger"]["lower_band"]
            percent_b = analysis_results["bollinger"].get("percent_b", (current_price - lower_band) / (upper_band - lower_band) if upper_band != lower_band else 0.5)
            signals["bollinger"] = {
                "price_above_upper": current_price > upper_band, "price_below_lower": current_price < lower_band,
                "percent_b": percent_b, "signal": "Sell" if current_price > upper_band else "Buy" if current_price < lower_band else "Neutral"
            }

        if "stochastic" in analysis_results:
            k_value = analysis_results["stochastic"]["k_value"]
            d_value = analysis_results["stochastic"]["d_value"]
            signals["stochastic"] = {
                "overbought": k_value > 80, "oversold": k_value < 20, "k_above_d": k_value > d_value,
                "signal": "Sell" if k_value > 80 else "Buy" if k_value < 20 else "Neutral"
            }

        if "ichimoku" in analysis_results:
            tenkan_sen = analysis_results["ichimoku"]["tenkan_sen"]
            kijun_sen = analysis_results["ichimoku"]["kijun_sen"]
            senkou_span_a = analysis_results["ichimoku"]["senkou_span_a"]
            senkou_span_b = analysis_results["ichimoku"]["senkou_span_b"]
            price_above_cloud = current_price > max(senkou_span_a, senkou_span_b)
            price_below_cloud = current_price < min(senkou_span_a, senkou_span_b)
            price_in_cloud = not price_above_cloud and not price_below_cloud
            bullish_cloud = senkou_span_a > senkou_span_b
            signals["ichimoku"] = {
                "price_above_cloud": price_above_cloud, "price_below_cloud": price_below_cloud,
                "price_in_cloud": price_in_cloud, "bullish_cloud": bullish_cloud,
                "tenkan_above_kijun": tenkan_sen > kijun_sen,
                "signal": "Strong Buy" if price_above_cloud and tenkan_sen > kijun_sen and bullish_cloud else
                         "Buy" if price_above_cloud or (tenkan_sen > kijun_sen and bullish_cloud) else
                         "Strong Sell" if price_below_cloud and tenkan_sen < kijun_sen and not bullish_cloud else
                         "Sell" if price_below_cloud or (tenkan_sen < kijun_sen and not bullish_cloud) else "Neutral"
            }

        if "psar" in analysis_results:
            psar_value = analysis_results["psar"]["psar_value"]
            signals["psar"] = {
                "trend": analysis_results["psar"]["trend"],
                "price_above_psar": current_price > psar_value, "signal": "Buy" if current_price > psar_value else "Sell"
            }

        overall_bullish = 0
        overall_bearish = 0
        if "moving_averages" in signals:
            if signals["moving_averages"]["trend"] == "Bullish": overall_bullish += 1
            elif signals["moving_averages"]["trend"] == "Bearish": overall_bearish += 1
        if "rsi" in signals:
            if signals["rsi"]["signal"] == "Buy": overall_bullish += 1
            elif signals["rsi"]["signal"] == "Sell": overall_bearish += 1
        if "macd" in signals:
            if signals["macd"]["signal"] == "Buy": overall_bullish += 1
            elif signals["macd"]["signal"] == "Sell": overall_bearish += 1
        if "bollinger" in signals:
            if signals["bollinger"]["signal"] == "Buy": overall_bullish += 1
            elif signals["bollinger"]["signal"] == "Sell": overall_bearish += 1
        if "stochastic" in signals:
            if signals["stochastic"]["signal"] == "Buy": overall_bullish += 1
            elif signals["stochastic"]["signal"] == "Sell": overall_bearish += 1
        if "ichimoku" in signals:
            if "Buy" in signals["ichimoku"]["signal"]: overall_bullish += 1
            elif "Sell" in signals["ichimoku"]["signal"]: overall_bearish += 1
        if "psar" in signals:
            if signals["psar"]["signal"] == "Buy": overall_bullish += 1
            elif signals["psar"]["signal"] == "Sell": overall_bearish += 1

        overall_signal = "Neutral"
        if overall_bullish > overall_bearish and overall_bullish >= 2:
            overall_signal = "Buy"
            if overall_bullish >= 4: overall_signal = "Strong Buy"
        elif overall_bearish > overall_bullish and overall_bearish >= 2:
            overall_signal = "Sell"
            if overall_bearish >= 4: overall_signal = "Strong Sell"

        signals["overall"] = {
            "signal": overall_signal,
            "bullish_count": overall_bullish,
            "bearish_count": overall_bearish,
            "confidence": max(overall_bullish, overall_bearish) / max(1, overall_bullish + overall_bearish)
        }
        return signals

    def _calculate_support_resistance(self, df: pd.DataFrame, window: int = 10) -> Tuple[List[float], List[float]]:
        try:
            close_prices = df["Close"].values
            high_prices = df["High"].values
            low_prices = df["Low"].values
            highs = self._find_peaks(high_prices, window)
            high_values = [float(high_prices[i]) for i in highs]
            lows = self._find_troughs(low_prices, window)
            low_values = [float(low_prices[i]) for i in lows]
            resistance_levels = self._filter_levels(high_values)
            support_levels = self._filter_levels(low_values)
            resistance_levels.sort()
            support_levels.sort()
            return support_levels, resistance_levels
        except Exception as e:
            self.logger.error(f"Error calculating support/resistance: {str(e)}")
            return [], []

    def _find_peaks(self, data: np.ndarray, window: int = 5) -> List[int]:
        peaks = []
        for i in range(window, len(data) - window):
            if data[i] == max(data[i - window:i + window + 1]):
                peaks.append(i)
        return peaks

    def _find_troughs(self, data: np.ndarray, window: int = 5) -> List[int]:
        troughs = []
        for i in range(window, len(data) - window):
            if data[i] == min(data[i - window:i + window + 1]):
                troughs.append(i)
        return troughs

    def _filter_levels(self, levels: List[float], threshold: float = 0.01) -> List[float]:
        if not levels:
            return []
        filtered = [levels[0]]
        for level in levels[1:]:
            if all(abs(level - existing) / existing > threshold for existing in filtered):
                filtered.append(level)
        return filtered

    def clear_cache(self):
        self.state.cached_analysis = {}
        self.state.last_cache_update = None
