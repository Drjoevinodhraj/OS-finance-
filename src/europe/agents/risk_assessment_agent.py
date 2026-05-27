from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import asyncio
import logging
from pydantic import BaseModel, Field

from src.europe.agents.base_agent import BaseAgent, AgentState
from src.europe.agents.market_data_agent import MarketDataAgent


class RiskAssessmentState(AgentState):
    cached_assessments: Dict[str, Any] = Field(default_factory=dict)
    risk_metrics: List[str] = Field(default_factory=lambda: ["beta", "volatility", "var", "sharpe", "sortino", "drawdown"])
    last_cache_update: Optional[datetime] = None
    cache_duration: int = 3600
    benchmark: str = "SPY"


class RiskAssessmentAgent(BaseAgent):
    def __init__(self, agent_id: str = "risk_assessment_agent", market_data_agent: MarketDataAgent = None):
        super().__init__(agent_id, "risk_assessment")
        self.state = RiskAssessmentState(agent_id=agent_id, agent_type="risk_assessment")
        self.logger = logging.getLogger(__name__)
        self.market_data_agent = market_data_agent or MarketDataAgent()

    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        self.update_status("running")
        try:
            portfolio = input_data.get("portfolio", {})
            benchmark = input_data.get("benchmark", self.state.benchmark)
            period = input_data.get("period", 365)
            metrics = input_data.get("metrics", self.state.risk_metrics)

            if not portfolio:
                raise ValueError("Portfolio is required")

            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=period)).strftime("%Y-%m-%d")

            self.state.add_message("system", "Fetching historical data for portfolio and benchmark")
            symbols = list(portfolio.keys())
            symbols.append(benchmark)

            historical_data = {}
            for symbol in symbols:
                self.state.add_message("system", f"Fetching data for {symbol}")
                data = await self.market_data_agent.fetch_market_data(symbol, start_date, end_date)
                if "error" in data:
                    self.logger.warning(f"Error fetching data for {symbol}: {data['error']}")
                    continue
                prices = [item.get("Close") or item.get("close") for item in data.get("historical_data", [])]
                prices = [p for p in prices if p is not None]
                dates = [item.get("Date") or item.get("date", "") for item in data.get("historical_data", [])]
                if prices:
                    historical_data[symbol] = {"prices": prices, "dates": dates}

            self.state.add_message("system", "Calculating portfolio returns")
            portfolio_returns, benchmark_returns = self._calculate_returns(historical_data, portfolio, benchmark)

            self.state.add_message("system", "Calculating risk metrics")
            risk_metrics = await self._calculate_risk_metrics(portfolio_returns, benchmark_returns, metrics)

            self.state.add_message("system", "Generating risk report")
            risk_report = await self._generate_risk_report(risk_metrics, portfolio)

            result = {
                "portfolio": portfolio, "benchmark": benchmark,
                "analysis_date": datetime.now().isoformat(),
                "risk_metrics": risk_metrics, "risk_report": risk_report
            }

            cache_key = f"{','.join(portfolio.keys())}_{benchmark}_{period}"
            self.state.cached_assessments[cache_key] = result
            self.state.last_cache_update = datetime.now()

            self.update_status("idle")
            return {"status": "success", "data": result}

        except Exception as e:
            self.logger.error(f"Error in risk assessment agent: {str(e)}")
            self.update_status("error")
            self.state.add_message("system", f"Error: {str(e)}")
            return {"status": "error", "message": str(e)}

    async def process(self, query: str) -> Dict[str, Any]:
        self.update_status("processing")
        self.state.add_message("user", query)
        import re
        symbols = re.findall(r'\b[A-Z]{1,5}\b', query.upper())
        if symbols:
            portfolio = {symbol: 1.0 / len(symbols) for symbol in symbols}
        else:
            portfolio = {"AAPL": 0.2, "MSFT": 0.2, "GOOGL": 0.2, "AMZN": 0.2, "META": 0.2}
        result = await self.run({"portfolio": portfolio, "period": 365, "metrics": self.state.risk_metrics})
        self.state.add_message("assistant", result)
        self.update_status("idle")
        return result

    def _calculate_returns(self, historical_data: Dict[str, Dict[str, List]], portfolio: Dict[str, float], benchmark: str) -> tuple:
        for symbol in list(portfolio.keys()):
            if symbol not in historical_data:
                self.logger.warning(f"No data for {symbol}, removing from portfolio")
                del portfolio[symbol]
        if not portfolio:
            raise ValueError("No valid symbols in portfolio")
        if benchmark not in historical_data:
            raise ValueError(f"No data for benchmark {benchmark}")

        total_weight = sum(portfolio.values())
        normalized_portfolio = {k: v / total_weight for k, v in portfolio.items()}

        returns = {}
        for symbol in normalized_portfolio:
            prices = historical_data[symbol]["prices"]
            daily_returns = [0.0]
            for i in range(1, len(prices)):
                daily_returns.append((prices[i] - prices[i - 1]) / prices[i - 1])
            returns[symbol] = daily_returns

        benchmark_prices = historical_data[benchmark]["prices"]
        benchmark_returns = [0.0]
        for i in range(1, len(benchmark_prices)):
            benchmark_returns.append((benchmark_prices[i] - benchmark_prices[i - 1]) / benchmark_prices[i - 1])

        portfolio_returns = []
        min_length = min(len(returns[symbol]) for symbol in normalized_portfolio)
        for i in range(min_length):
            weighted_return = sum(returns[symbol][i] * normalized_portfolio[symbol] for symbol in normalized_portfolio)
            portfolio_returns.append(weighted_return)

        benchmark_returns = benchmark_returns[:min_length]
        return portfolio_returns, benchmark_returns

    async def _calculate_risk_metrics(self, portfolio_returns: List[float], benchmark_returns: List[float], metrics: List[str]) -> Dict[str, Any]:
        result = {}
        portfolio_returns_np = np.array(portfolio_returns, dtype=float)
        benchmark_returns_np = np.array(benchmark_returns, dtype=float)

        if "beta" in metrics:
            covariance = np.cov(portfolio_returns_np, benchmark_returns_np)[0, 1]
            benchmark_variance = np.var(benchmark_returns_np)
            result["beta"] = float(covariance / benchmark_variance) if benchmark_variance != 0 else 1.0

        if "volatility" in metrics:
            daily_std = float(np.std(portfolio_returns_np))
            result["volatility"] = float(daily_std * np.sqrt(252))

        if "var" in metrics:
            result["var"] = {
                "var_95": float(np.percentile(portfolio_returns_np, 5)),
                "var_99": float(np.percentile(portfolio_returns_np, 1))
            }

        if "sharpe" in metrics:
            risk_free_rate = 0.02 / 252
            excess_returns = portfolio_returns_np - risk_free_rate
            mean_excess_return = float(np.mean(excess_returns))
            daily_std = float(np.std(portfolio_returns_np))
            result["sharpe"] = float((mean_excess_return / daily_std) * np.sqrt(252)) if daily_std != 0 else 0.0

        if "sortino" in metrics:
            risk_free_rate = 0.02 / 252
            excess_returns = portfolio_returns_np - risk_free_rate
            mean_excess_return = float(np.mean(excess_returns))
            negative_returns = portfolio_returns_np[portfolio_returns_np < 0]
            downside_deviation = float(np.std(negative_returns)) if len(negative_returns) > 0 else 0.0001
            result["sortino"] = float((mean_excess_return / downside_deviation) * np.sqrt(252)) if downside_deviation != 0 else 0.0

        if "drawdown" in metrics:
            cumulative_returns = np.cumprod(1 + portfolio_returns_np)
            running_max = np.maximum.accumulate(cumulative_returns)
            drawdown = (cumulative_returns - running_max) / running_max
            result["max_drawdown"] = float(np.min(drawdown))

        return result

    async def _generate_risk_report(self, risk_metrics: Dict[str, Any], portfolio: Dict[str, float]) -> Dict[str, Any]:
        report = {"summary": "", "risk_level": "", "recommendations": []}
        risk_level = "moderate"

        if "volatility" in risk_metrics:
            volatility = risk_metrics["volatility"]
            risk_level = "high" if volatility > 0.25 else ("low" if volatility < 0.15 else "moderate")

        if "beta" in risk_metrics:
            beta = risk_metrics["beta"]
            if beta > 1.2: risk_level = "very high" if risk_level == "high" else "high"
            elif beta < 0.8: risk_level = "very low" if risk_level == "low" else "low"

        report["risk_level"] = risk_level
        summary = f"The portfolio has a {risk_level} risk profile. "

        if "beta" in risk_metrics:
            beta = risk_metrics["beta"]
            summary += f"With a beta of {beta:.2f}, it {'is more' if beta > 1 else 'is less' if beta < 1 else 'moves in line with'} volatile than the market. "
        if "volatility" in risk_metrics:
            summary += f"The portfolio has an annualized volatility of {risk_metrics['volatility'] * 100:.2f}%. "
        if "sharpe" in risk_metrics:
            sharpe = risk_metrics["sharpe"]
            summary += f"The Sharpe ratio is {sharpe:.2f}, indicating {'good' if sharpe > 1 else 'acceptable' if sharpe > 0.5 else 'poor'} risk-adjusted returns. "
        if "max_drawdown" in risk_metrics:
            summary += f"The maximum historical drawdown is {risk_metrics['max_drawdown'] * 100:.2f}%. "

        report["summary"] = summary
        recommendations = []
        if len(portfolio) < 5:
            recommendations.append("Consider increasing portfolio diversification by adding more assets.")
        if "beta" in risk_metrics:
            beta = risk_metrics["beta"]
            if beta > 1.2:
                recommendations.append("The portfolio has high market sensitivity. Consider adding defensive stocks or bonds.")
            elif beta < 0.8:
                recommendations.append("The portfolio has low market sensitivity. Consider adding growth stocks for higher returns.")
        if "sharpe" in risk_metrics and risk_metrics["sharpe"] < 0.5:
            recommendations.append("Risk-adjusted returns are low. Consider rebalancing.")
        if "max_drawdown" in risk_metrics and risk_metrics["max_drawdown"] < -0.2:
            recommendations.append("Significant drawdowns experienced. Consider adding uncorrelated assets.")

        report["recommendations"] = recommendations
        return report

    def set_benchmark(self, benchmark: str):
        self.state.benchmark = benchmark

    def clear_cache(self):
        self.state.cached_assessments = {}
        self.state.last_cache_update = None
