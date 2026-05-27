from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy.orm import Session
import asyncio

from app.backend.database import get_db
from app.backend.services.api_key_service import ApiKeyService
from app.backend.services.portfolio import create_portfolio
from app.backend.services.backtest_service import BacktestService
from app.backend.services.graph import create_graph, parse_quantwise_response
from src.utils.analysts import ANALYST_CONFIG

router = APIRouter(prefix="/api")

class SimpleBacktestRequest(BaseModel):
    ticker: str
    start_date: str
    end_date: str
    initial_capital: float = 100000.0
    model_name: Optional[str] = "gpt-4.1"
    model_provider: Optional[str] = "OpenAI"

@router.post("/backtest/run")
async def run_simple_backtest(request: SimpleBacktestRequest, db: Session = Depends(get_db)):
    try:
        tickers = [request.ticker]

        portfolio = create_portfolio(
            initial_cash=request.initial_capital,
            margin_requirement=0.0,
            tickers=tickers,
            portfolio_positions=[]
        )

        analyst_ids = ["warren_buffett", "bill_ackman"]
        nodes = []
        edges = []
        for i, aid in enumerate(analyst_ids):
            nodes.append({"id": aid, "type": "analyst", "data": {"agentId": aid}, "position": {"x": 100, "y": i * 100}})
            if i == 0:
                edges.append({"id": f"start-{aid}", "source": "start_node", "target": aid})
            else:
                edges.append({"id": f"e-{i}", "source": analyst_ids[i-1], "target": aid})

        graph = create_graph(graph_nodes=nodes, graph_edges=edges)
        graph = graph.compile()

        api_key_service = ApiKeyService(db)
        api_keys = api_key_service.get_api_keys_dict()

        request_data = SimpleRequest(api_keys=api_keys)
        backtest_service = BacktestService(
            graph=graph,
            portfolio=portfolio,
            tickers=tickers,
            start_date=request.start_date,
            end_date=request.end_date,
            initial_capital=request.initial_capital,
            model_name=request.model_name,
            model_provider=request.model_provider,
            request=request_data,
        )

        result = await backtest_service.run_backtest_async()

        return {
            "ticker": request.ticker,
            "start_date": request.start_date,
            "end_date": request.end_date,
            "initial_capital": request.initial_capital,
            "total_days": len(result["results"]),
            "results": result["results"],
            "performance_metrics": result["performance_metrics"],
            "final_portfolio": result["final_portfolio"],
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class SimpleRequest:
    def __init__(self, api_keys=None):
        self.api_keys = api_keys or {}
