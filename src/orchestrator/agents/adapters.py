from __future__ import annotations

from typing import Any


def build_agent_state(
    ticker: str | None = None,
    prices: list | None = None,
    financial_metrics: list | None = None,
    news: list | None = None,
    insider_trades: list | None = None,
    portfolio: dict | None = None,
    extra: dict | None = None,
) -> dict[str, Any]:
    return {
        "messages": [],
        "data": {
            "tickers": [ticker] if ticker else [],
            "start_date": (extra or {}).get("start_date", ""),
            "end_date": (extra or {}).get("end_date", ""),
            "portfolio": portfolio or {},
            "current_prices": {},
            "analyst_signals": {},
            "prices": prices or [],
            "financial_metrics": financial_metrics or [],
            "news": news or [],
            "insider_trades": insider_trades or [],
        },
        "metadata": {
            "show_reasoning": True,
            "model_name": (extra or {}).get("model_name", "gpt-4o"),
            "model_provider": (extra or {}).get("model_provider", "OpenAI"),
        },
    }


def sentiment_agent_adapter(input_data: dict[str, Any]) -> dict[str, Any]:
    ticker = input_data.get("ticker", "")
    try:
        from src.agents.sentiment import sentiment_analyst_agent
        state = build_agent_state(ticker=ticker)
        result = sentiment_analyst_agent(state, agent_id="orchestrator_sentiment")
        signals = result.get("data", {}).get("analyst_signals", {}).get("orchestrator_sentiment", {})
        return {
            "status": "ok",
            "agent": "sentiment",
            "ticker": ticker,
            "signals": signals,
            "input_keys": list(input_data.keys()),
        }
    except Exception as e:
        return {"status": "error", "agent": "sentiment", "error": str(e)}


def fundamentals_agent_adapter(input_data: dict[str, Any]) -> dict[str, Any]:
    ticker = input_data.get("ticker", "")
    try:
        from src.agents.fundamentals import fundamentals_analyst_agent
        state = build_agent_state(ticker=ticker)
        result = fundamentals_analyst_agent(state, agent_id="orchestrator_fundamentals")
        signals = result.get("data", {}).get("analyst_signals", {}).get("orchestrator_fundamentals", {})
        return {
            "status": "ok",
            "agent": "fundamentals",
            "ticker": ticker,
            "signals": signals,
            "input_keys": list(input_data.keys()),
        }
    except Exception as e:
        return {"status": "error", "agent": "fundamentals", "error": str(e)}


def technicals_agent_adapter(input_data: dict[str, Any]) -> dict[str, Any]:
    ticker = input_data.get("ticker", "")
    try:
        from src.agents.technicals import technical_analyst_agent
        state = build_agent_state(ticker=ticker)
        result = technical_analyst_agent(state, agent_id="orchestrator_technicals")
        signals = result.get("data", {}).get("analyst_signals", {}).get("orchestrator_technicals", {})
        return {
            "status": "ok",
            "agent": "technicals",
            "ticker": ticker,
            "signals": signals,
            "input_keys": list(input_data.keys()),
        }
    except Exception as e:
        return {"status": "error", "agent": "technicals", "error": str(e)}


def valuation_agent_adapter(input_data: dict[str, Any]) -> dict[str, Any]:
    ticker = input_data.get("ticker", "")
    try:
        from src.agents.valuation import valuation_analyst_agent
        state = build_agent_state(ticker=ticker)
        result = valuation_analyst_agent(state, agent_id="orchestrator_valuation")
        signals = result.get("data", {}).get("analyst_signals", {}).get("orchestrator_valuation", {})
        return {
            "status": "ok",
            "agent": "valuation",
            "ticker": ticker,
            "signals": signals,
        }
    except Exception as e:
        return {"status": "error", "agent": "valuation", "error": str(e)}


def news_sentiment_agent_adapter(input_data: dict[str, Any]) -> dict[str, Any]:
    ticker = input_data.get("ticker", "")
    try:
        from src.agents.news_sentiment import news_sentiment_agent
        state = build_agent_state(ticker=ticker)
        result = news_sentiment_agent(state, agent_id="orchestrator_news")
        signals = result.get("data", {}).get("analyst_signals", {}).get("orchestrator_news", {})
        return {
            "status": "ok",
            "agent": "news_sentiment",
            "ticker": ticker,
            "signals": signals,
        }
    except Exception as e:
        return {"status": "error", "agent": "news_sentiment", "error": str(e)}


def all_agents_workflow_adapter(input_data: dict[str, Any]) -> dict[str, Any]:
    ticker = input_data.get("ticker", "")
    results = {}
    errors = []
    adapters = [
        ("sentiment", sentiment_agent_adapter),
        ("fundamentals", fundamentals_agent_adapter),
        ("technicals", technicals_agent_adapter),
        ("valuation", valuation_agent_adapter),
        ("news_sentiment", news_sentiment_agent_adapter),
    ]
    for name, adapter in adapters:
        try:
            r = adapter(input_data)
            results[name] = r
            if r.get("status") == "error":
                errors.append(f"{name}: {r.get('error')}")
        except Exception as e:
            errors.append(f"{name}: {e}")
            results[name] = {"status": "error", "error": str(e)}
    return {
        "status": "ok" if not errors else "partial",
        "ticker": ticker,
        "agents_executed": len(results),
        "agents": results,
        "errors": errors,
    }


AGENT_REGISTRY: dict[str, Any] = {
    "sentiment": sentiment_agent_adapter,
    "fundamentals": fundamentals_agent_adapter,
    "technicals": technicals_agent_adapter,
    "valuation": valuation_agent_adapter,
    "news_sentiment": news_sentiment_agent_adapter,
    "all": all_agents_workflow_adapter,
}

# Register FinLLM agents (lazy import — models load on first call)
try:
    from src.orchestrator.agents.finllm import finchat_agent, finsent_agent
    AGENT_REGISTRY["finchat"] = finchat_agent
    AGENT_REGISTRY["finsent"] = finsent_agent
except ImportError:
    pass

# Register stochastic-rs quant agents
try:
    from src.orchestrator.agents.stochastic import monte_carlo_agent, option_pricing_agent, risk_metrics_agent
    AGENT_REGISTRY["monte-carlo"] = monte_carlo_agent
    AGENT_REGISTRY["option-pricing"] = option_pricing_agent
    AGENT_REGISTRY["risk-metrics"] = risk_metrics_agent
except ImportError:
    pass

# Register portfolio optimization agents (Rust quant-engine CLI)
try:
    from src.orchestrator.agents.optimization import portfolio_optimizer_agent, efficient_frontier_agent
    AGENT_REGISTRY["portfolio-optimizer"] = portfolio_optimizer_agent
    AGENT_REGISTRY["efficient-frontier"] = efficient_frontier_agent
except ImportError:
    pass

# Register backtesting agents
try:
    from src.orchestrator.agents.backtest import run_backtest_agent
    AGENT_REGISTRY["run-backtest"] = run_backtest_agent
except ImportError:
    pass

# Register data pipeline agents
try:
    from src.orchestrator.agents.data_pipeline import (
        ingest_csv_agent, ingest_json_agent, ingest_api_agent,
        generate_synthetic_agent, load_data_dir_agent,
    )
    AGENT_REGISTRY["ingest-csv"] = ingest_csv_agent
    AGENT_REGISTRY["ingest-json"] = ingest_json_agent
    AGENT_REGISTRY["ingest-api"] = ingest_api_agent
    AGENT_REGISTRY["generate-synthetic"] = generate_synthetic_agent
    AGENT_REGISTRY["load-data-dir"] = load_data_dir_agent
except ImportError:
    pass

# Register ML agents
try:
    from src.orchestrator.agents.ml import (
        train_model_agent, predict_model_agent, list_models_agent,
    )
    AGENT_REGISTRY["train-model"] = train_model_agent
    AGENT_REGISTRY["predict-model"] = predict_model_agent
    AGENT_REGISTRY["list-models"] = list_models_agent
except ImportError:
    pass
