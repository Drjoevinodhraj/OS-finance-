from fastapi import APIRouter

from app.backend.routes.quantwise import router as quantwise_router
from app.backend.routes.health import router as health_router
from app.backend.routes.storage import router as storage_router
from app.backend.routes.flows import router as flows_router
from app.backend.routes.flow_runs import router as flow_runs_router
from app.backend.routes.ollama import router as ollama_router
from app.backend.routes.language_models import router as language_models_router
from app.backend.routes.api_keys import router as api_keys_router
from app.backend.routes.backtest import router as backtest_router
from app.backend.routes.finllm import router as finllm_router
from app.backend.routes.optimization import router as optimization_router
from app.backend.routes.quant import router as quant_router
from app.backend.routes.workflow import router as workflow_router
from app.backend.routes.thirdfi import router as thirdfi_router
from app.backend.routes.defi_intelligence import router as defi_intelligence_router
from app.backend.routes.europe import router as europe_router
from app.backend.routes.finance_team import router as finance_team_router
from app.backend.routes.research import router as research_router
from app.backend.routes.earnings import router as earnings_router
from app.backend.routes.insider_trades import router as insider_trades_router
from app.backend.routes.event_study import router as event_study_router
from app.backend.routes.sentiment import router as sentiment_router
from app.backend.routes.ml_trainer import router as ml_trainer_router
from app.backend.routes.signals import router as signals_router
from app.backend.routes.features import router as features_router
from app.backend.routes.risk_manager import router as risk_manager_router
from app.backend.routes.execution import router as execution_router
from app.backend.routes.options import router as options_router
from app.backend.routes.scanner import router as scanner_router

# Main API router
api_router = APIRouter()

# Include sub-routers
api_router.include_router(health_router, tags=["health"])
api_router.include_router(quantwise_router, tags=["quantwise"])
api_router.include_router(storage_router, tags=["storage"])
api_router.include_router(flows_router, tags=["flows"])
api_router.include_router(flow_runs_router, tags=["flow-runs"])
api_router.include_router(ollama_router, tags=["ollama"])
api_router.include_router(language_models_router, tags=["language-models"])
api_router.include_router(api_keys_router, tags=["api-keys"])
api_router.include_router(backtest_router, tags=["backtest"])
api_router.include_router(finllm_router, tags=["finllm"])
api_router.include_router(optimization_router, tags=["optimization"])
api_router.include_router(quant_router, tags=["quant"])
api_router.include_router(workflow_router, tags=["workflow"])
api_router.include_router(thirdfi_router, tags=["thirdfi"])
api_router.include_router(defi_intelligence_router, tags=["defi-intelligence"])
api_router.include_router(europe_router, tags=["europe"])
api_router.include_router(finance_team_router, tags=["finance-team"])
api_router.include_router(research_router, tags=["research"])
api_router.include_router(earnings_router, tags=["earnings"])
api_router.include_router(insider_trades_router, tags=["insider-trades"])
api_router.include_router(event_study_router, tags=["event-study"])
api_router.include_router(sentiment_router, tags=["sentiment"])
api_router.include_router(ml_trainer_router, tags=["ml"])
api_router.include_router(signals_router, tags=["signals"])
api_router.include_router(features_router, tags=["features"])
api_router.include_router(risk_manager_router, tags=["risk"])
api_router.include_router(execution_router, tags=["execution"])
api_router.include_router(options_router, tags=["options"])
api_router.include_router(scanner_router, tags=["scanner"])
