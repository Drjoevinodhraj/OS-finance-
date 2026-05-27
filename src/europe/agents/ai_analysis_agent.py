import openai
import json
import asyncio
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime
import os
from dataclasses import dataclass


@dataclass
class TechnicalIndicators:
    rsi: float
    macd: Dict[str, float]
    bollinger_bands: Dict[str, float]
    moving_averages: Dict[str, float]
    volume_analysis: Dict[str, Any]
    support_resistance: Dict[str, float]


@dataclass
class StockData:
    symbol: str
    current_price: float
    price_change: float
    price_change_percent: float
    volume: int
    market_cap: Optional[str]
    day_range: Dict[str, float]
    week_52_range: Dict[str, float]
    market: Optional[str] = 'EU'
    currency: Optional[str] = 'EUR'


class AIAnalysisAgent:
    def __init__(self):
        self.client = None
        self.initialize_openai()

    def initialize_openai(self):
        try:
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                try:
                    with open('settings.json', 'r') as f:
                        settings = json.load(f)
                        api_key = settings.get('openai_api_key')
                except Exception:
                    pass
            if api_key:
                from openai import OpenAI
                self.client = OpenAI(api_key=api_key)
            else:
                self.client = None
        except Exception as e:
            print(f"Error initializing OpenAI: {e}")
            self.client = None

    async def analyze_stock_comprehensive(self, stock_data: StockData, technical_indicators: TechnicalIndicators,
                                          time_period: str = "3M", market_context: Optional[Dict] = None) -> Dict[str, str]:
        if not self.client:
            return self._get_fallback_analysis(stock_data, technical_indicators)
        try:
            analysis_prompt = self._create_analysis_prompt(stock_data, technical_indicators, time_period, market_context)
            response = await self._get_openai_analysis(analysis_prompt)
            return self._parse_ai_response(response)
        except Exception as e:
            print(f"Error in AI analysis: {e}")
            return self._get_fallback_analysis(stock_data, technical_indicators)

    def _create_analysis_prompt(self, stock_data: StockData, technical_indicators: TechnicalIndicators,
                                 time_period: str, market_context: Optional[Dict]) -> str:
        price_position_52w = ((stock_data.current_price - stock_data.week_52_range['low']) /
                              (stock_data.week_52_range['high'] - stock_data.week_52_range['low'])) * 100 if stock_data.week_52_range['high'] != stock_data.week_52_range['low'] else 50
        rsi_interpretation = self._get_rsi_interpretation(technical_indicators.rsi)
        macd_signal = self._get_macd_signal(technical_indicators.macd)
        bb_position = self._get_bollinger_position(stock_data.current_price, technical_indicators.bollinger_bands)
        currency_symbol = '€' if stock_data.currency == 'EUR' else '£' if stock_data.currency == 'GBP' else 'CHF' if stock_data.currency == 'CHF' else '$'

        prompt = f"""
You are a CFA-level quantitative analyst specializing in European equity markets. Conduct a comprehensive technical and fundamental analysis of {stock_data.symbol} in European markets.

=== MARKET DATA ANALYSIS ===
Symbol: {stock_data.symbol}
Current Price: {currency_symbol}{stock_data.current_price:.2f}
Intraday Change: {stock_data.price_change:+.2f} ({stock_data.price_change_percent:+.2f}%)
Daily Range: {currency_symbol}{stock_data.day_range['low']:.2f} - {currency_symbol}{stock_data.day_range['high']:.2f}
52-Week Range: {currency_symbol}{stock_data.week_52_range['low']:.2f} - {currency_symbol}{stock_data.week_52_range['high']:.2f}
52W Position: {price_position_52w:.1f}%
Market Capitalization: {stock_data.market_cap or 'N/A'}
Currency: {stock_data.currency}
Analysis Period: {time_period}

=== TECHNICAL INDICATOR MATRIX ===
RSI(14): {technical_indicators.rsi:.2f} [{rsi_interpretation}]
MACD Line: {technical_indicators.macd.get('macd', 0):.4f}
MACD Signal: {technical_indicators.macd.get('signal', 0):.4f}
MACD Histogram: {technical_indicators.macd.get('histogram', 0):.4f}
MACD Signal: {macd_signal}
SMA(20): {currency_symbol}{technical_indicators.moving_averages.get('sma20', 0):.2f}
SMA(50): {currency_symbol}{technical_indicators.moving_averages.get('sma50', 0):.2f}
Bollinger Upper: {currency_symbol}{technical_indicators.bollinger_bands.get('upper', 0):.2f}
Bollinger Middle: {currency_symbol}{technical_indicators.bollinger_bands.get('middle', 0):.2f}
Bollinger Lower: {currency_symbol}{technical_indicators.bollinger_bands.get('lower', 0):.2f}
BB Position: {bb_position}
Current Volume: {technical_indicators.volume_analysis.get('current_volume', 0):,}
Average Volume: {technical_indicators.volume_analysis.get('avg_volume', 0):,.0f}
Volume Trend: {technical_indicators.volume_analysis.get('volume_trend', 'N/A')}
Key Support: {currency_symbol}{technical_indicators.support_resistance.get('support', 0):.2f}
Key Resistance: {currency_symbol}{technical_indicators.support_resistance.get('resistance', 0):.2f}

=== EUROPEAN MARKET CONTEXT ===
Market Hours: Varies by exchange (typically 8:00-16:30 local time)
Currency: {stock_data.currency}
Primary Exchanges: Euronext, Xetra, LSE, SIX, Borsa Italiana, Bolsa de Madrid
Regulatory Body: ESMA (European Securities and Markets Authority) + local regulators
Key Considerations: ECB policy, EU economic data, sector rotations, cross-border M&A, regulatory framework

Provide analysis as JSON with keys: overall_sentiment, price_analysis, technical_summary, volume_insights, support_resistance, risk_assessment, short_term_outlook, key_levels, trading_suggestion
"""
        return prompt

    async def _get_openai_analysis(self, prompt: str) -> str:
        try:
            response = await asyncio.to_thread(
                self.client.chat.completions.create,
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a professional financial analyst providing educational stock market analysis focused on European markets."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.3
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"OpenAI API error: {e}")
            raise

    def _parse_ai_response(self, response: str) -> Dict[str, str]:
        try:
            if response.strip().startswith('{'):
                return json.loads(response)
            return {"overall_sentiment": "Neutral", "price_analysis": response[:200],
                    "technical_summary": "Analysis based on current technical indicators.",
                    "volume_insights": "Volume analysis indicates normal trading activity.",
                    "support_resistance": "Key levels identified from recent price action.",
                    "risk_assessment": "Standard market risks apply.",
                    "short_term_outlook": "Monitor key technical levels for direction.",
                    "key_levels": "See support and resistance analysis.",
                    "trading_suggestion": "Educational analysis only - consult financial advisor."}
        except json.JSONDecodeError:
            return self._create_fallback_structured_response(response)

    def _create_fallback_structured_response(self, text: str) -> Dict[str, str]:
        sentences = text.split('. ')
        return {
            "overall_sentiment": "Neutral",
            "price_analysis": '. '.join(sentences[:2]) if len(sentences) >= 2 else text[:150],
            "technical_summary": '. '.join(sentences[2:4]) if len(sentences) >= 4 else "Technical analysis in progress.",
            "volume_insights": "Volume patterns suggest normal market activity.",
            "support_resistance": "Key levels identified from price action.",
            "risk_assessment": "Standard market risks apply to this position.",
            "short_term_outlook": "Monitor technical indicators for trend confirmation.",
            "key_levels": "Watch major support and resistance zones.",
            "trading_suggestion": "Educational analysis only - not financial advice."
        }

    def _get_fallback_analysis(self, stock_data: StockData, technical_indicators: TechnicalIndicators) -> Dict[str, str]:
        currency_symbol = '€' if stock_data.currency == 'EUR' else '£' if stock_data.currency == 'GBP' else 'CHF' if stock_data.currency == 'CHF' else '$'
        sentiment_score = 0
        confidence_factors = []

        if technical_indicators.rsi > 75:
            sentiment_score -= 2; confidence_factors.append("RSI extremely overbought")
        elif technical_indicators.rsi > 65:
            sentiment_score -= 1; confidence_factors.append("RSI overbought")
        elif technical_indicators.rsi < 25:
            sentiment_score += 2; confidence_factors.append("RSI extremely oversold")
        elif technical_indicators.rsi < 35:
            sentiment_score += 1; confidence_factors.append("RSI oversold")

        macd_line = technical_indicators.macd.get('macd', 0)
        signal_line = technical_indicators.macd.get('signal', 0)
        if macd_line > signal_line:
            sentiment_score += 1; confidence_factors.append("MACD bullish crossover")
        else:
            sentiment_score -= 1; confidence_factors.append("MACD bearish crossover")

        if stock_data.price_change_percent > 3:
            sentiment_score += 1; confidence_factors.append("Strong positive momentum")
        elif stock_data.price_change_percent < -3:
            sentiment_score -= 1; confidence_factors.append("Strong negative momentum")

        sma20 = technical_indicators.moving_averages.get('sma20', stock_data.current_price)
        sma50 = technical_indicators.moving_averages.get('sma50', stock_data.current_price)
        if stock_data.current_price > sma20 > sma50:
            sentiment_score += 1; confidence_factors.append("Price above rising MAs")
        elif stock_data.current_price < sma20 < sma50:
            sentiment_score -= 1; confidence_factors.append("Price below falling MAs")

        if sentiment_score >= 2: sentiment = "Bullish (High Confidence)"
        elif sentiment_score == 1: sentiment = "Moderately Bullish (65% confidence)"
        elif sentiment_score == -1: sentiment = "Moderately Bearish (65% confidence)"
        elif sentiment_score <= -2: sentiment = "Bearish (High Confidence)"
        else: sentiment = "Neutral (Mixed Signals)"

        week_52_position = ((stock_data.current_price - stock_data.week_52_range['low']) /
                            (stock_data.week_52_range['high'] - stock_data.week_52_range['low'])) * 100 if stock_data.week_52_range['high'] != stock_data.week_52_range['low'] else 50
        price_direction = "higher" if stock_data.price_change > 0 else "lower"
        intraday_range = ((stock_data.current_price - stock_data.day_range['low']) /
                          (stock_data.day_range['high'] - stock_data.day_range['low'])) * 100 if stock_data.day_range['high'] != stock_data.day_range['low'] else 50

        price_analysis = (f"{stock_data.symbol} moved {price_direction} to {currency_symbol}{stock_data.current_price:.2f} "
                          f"({stock_data.price_change_percent:+.2f}%), positioned at {intraday_range:.1f}% of today's range. "
                          f"The stock trades at {week_52_position:.1f}% of its 52-week range.")

        technical_summary = (f"RSI(14) at {technical_indicators.rsi:.1f}. "
                             f"MACD analysis reveals {'bullish' if macd_line > signal_line else 'bearish'} signals. "
                             f"Price vs SMA20({sma20:.2f}) vs SMA50({sma50:.2f}) suggests "
                             f"{'bullish' if stock_data.current_price > sma20 > sma50 else 'bearish' if stock_data.current_price < sma20 < sma50 else 'mixed'} alignment.")

        current_vol = technical_indicators.volume_analysis.get('current_volume', 0)
        avg_vol = technical_indicators.volume_analysis.get('avg_volume', 1)
        vol_ratio = current_vol / avg_vol if avg_vol > 0 else 1
        vol_trend = technical_indicators.volume_analysis.get('volume_trend', 'neutral')

        volume_insights = (f"Volume: {current_vol:,} shares ({vol_ratio:.1f}x average). "
                           f"Trend: {vol_trend}. "
                           f"{'Institutional accumulation' if vol_trend == 'increasing' and stock_data.price_change_percent > 0 else 'Distribution pressure' if vol_trend == 'increasing' and stock_data.price_change_percent < 0 else 'Balanced participation'}.")

        support = technical_indicators.support_resistance.get('support', stock_data.current_price * 0.97)
        resistance = technical_indicators.support_resistance.get('resistance', stock_data.current_price * 1.03)
        support_distance = abs((stock_data.current_price - support) / stock_data.current_price) * 100
        resistance_distance = abs((resistance - stock_data.current_price) / stock_data.current_price) * 100

        support_resistance = (f"Support at {currency_symbol}{support:.2f} ({support_distance:.1f}% below), "
                              f"Resistance at {currency_symbol}{resistance:.2f} ({resistance_distance:.1f}% above). "
                              f"Risk-reward: {resistance_distance / support_distance:.2f}:1.")

        volatility_estimate = abs(stock_data.price_change_percent) * 1.5
        risk_assessment = (f"Daily volatility estimate: {volatility_estimate:.1f}%. "
                           f"Risk level: {'Elevated' if abs(sentiment_score) <= 1 else 'High'} environment. "
                           f"Position sizing should account for {volatility_estimate * 3:.1f}% potential adverse moves.")

        short_term_outlook = (f"1-2 week outlook: {sentiment}. "
                              f"Primary catalyst: {'earnings' if week_52_position > 80 or week_52_position < 20 else 'technical levels'}.")

        key_levels = (f"Resistance: {currency_symbol}{resistance:.2f}, {currency_symbol}{stock_data.week_52_range['high']:.2f} (52W). "
                      f"Support: {currency_symbol}{support:.2f}, {currency_symbol}{sma20:.2f} (20-day MA).")

        entry_criteria = f"above {currency_symbol}{resistance:.2f}" if sentiment_score > 0 else f"below {currency_symbol}{support:.2f}"
        stop_loss = f"{currency_symbol}{support * 0.98:.2f}" if sentiment_score > 0 else f"{currency_symbol}{resistance * 1.02:.2f}"
        profit_target = f"{currency_symbol}{resistance * 1.08:.2f}" if sentiment_score > 0 else f"{currency_symbol}{support * 0.92:.2f}"

        trading_suggestion = (f"Educational framework: {'Long' if sentiment_score > 0 else 'Short'} bias with entry {entry_criteria}. "
                              f"Stop-loss at {stop_loss}, target {profit_target}. "
                              f"Position sizing: {'1-2%' if abs(sentiment_score) >= 2 else '0.5-1%'} of portfolio.")

        return {
            "overall_sentiment": sentiment,
            "price_analysis": price_analysis,
            "technical_summary": technical_summary,
            "volume_insights": volume_insights,
            "support_resistance": support_resistance,
            "risk_assessment": risk_assessment,
            "short_term_outlook": short_term_outlook,
            "key_levels": key_levels,
            "trading_suggestion": trading_suggestion
        }

    def _get_rsi_interpretation(self, rsi: float) -> str:
        if rsi >= 80: return "Extremely Overbought"
        if rsi >= 70: return "Overbought"
        if rsi >= 60: return "Bullish Momentum"
        if rsi >= 40: return "Neutral Zone"
        if rsi >= 30: return "Bearish Momentum"
        if rsi >= 20: return "Oversold"
        return "Extremely Oversold"

    def _get_macd_signal(self, macd_data: Dict[str, float]) -> str:
        macd_line = macd_data.get('macd', 0)
        signal_line = macd_data.get('signal', 0)
        histogram = macd_data.get('histogram', 0)
        if macd_line > signal_line:
            return "Bullish - MACD above signal" + (" with positive momentum" if histogram > 0 else " but momentum declining")
        return "Bearish - MACD below signal" + (" with negative momentum" if histogram < 0 else " but momentum strengthening")

    def _get_bollinger_position(self, current_price: float, bb_data: Dict[str, float]) -> str:
        upper = bb_data.get('upper', 0)
        lower = bb_data.get('lower', 0)
        middle = bb_data.get('middle', 0)
        if current_price >= upper: return "Above Upper Band - Overbought"
        if current_price >= middle: return f"Upper Half ({((current_price - middle) / (upper - middle)) * 100:.1f}% to upper)"
        if current_price >= lower: return f"Lower Half ({((current_price - lower) / (middle - lower)) * 100:.1f}% to middle)"
        return "Below Lower Band - Oversold"
