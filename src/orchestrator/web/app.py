from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Optional

import os
from pathlib import Path

from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pydantic import BaseModel

from src.orchestrator.cli import WORKFLOW_REGISTRY, SINGLE_ROLE_WORKFLOWS, create_workflow
from src.orchestrator.roles.shared_context import SharedContext
from src.orchestrator.web.auth import AuthMiddleware, create_api_key, revoke_api_key, get_current_user, require_role, JWT
from src.orchestrator.web.gateway import APIGatewayMiddleware, SlidingWindowRateLimiter, RequestCache, RequestValidator
from src.orchestrator.core.tenant import TenantProvider, Tenant, TenantAwareStore
from src.orchestrator.compliance.audit import AuditTrail, ComplianceReport, DataRetentionPolicy
from src.orchestrator.core.ml_step import ModelRegistry, LinearRegression, SimpleRegressor, ARIMAModel, DecisionTree, RandomForest
from src.orchestrator.core.trading.oms import OrderManager, OrderSide, OrderType, OrderStatus
from src.orchestrator.core.trading.portfolio import Portfolio, RiskManager
from src.orchestrator.core.trading.backtest import BacktestEngine, BacktestResult
from src.orchestrator.core.features import FeaturePipeline
from src.orchestrator.core.persistence import SQLiteStore

app = FastAPI(title="AI Hedge Fund Orchestrator", version="2.0.0")

_template_dir = str(Path(__file__).resolve().parent / "templates")
_jinja_env = Environment(
    loader=FileSystemLoader(_template_dir),
    autoescape=select_autoescape(["html", "xml"]),
)
_jinja_env.filters["tojson_pretty"] = lambda o: json.dumps(o, indent=2, default=str)


def _render(template_name: str, context: dict) -> str:
    template = _jinja_env.get_template(template_name)
    return template.render(**context)

# in-memory store for workflow results (tenant-aware)
results_store: dict[str, dict[str, Any]] = {}
tenant_store = TenantAwareStore()

# Auth & Gateway
_jwt = JWT()
app.add_middleware(AuthMiddleware, jwt_secret=_jwt._secret)
app.add_middleware(
    APIGatewayMiddleware,
    rate_limiter=SlidingWindowRateLimiter(max_requests=120, window_seconds=60),
    request_cache=RequestCache(ttl_seconds=30),
)

# Compliance
audit_trail = AuditTrail.get_instance()
compliance_reports = ComplianceReport(audit_trail)
retention_policy = DataRetentionPolicy(audit_trail)


# --- Pydantic models ---

class WorkflowRunRequest(BaseModel):
    company: str = ""
    ticker: str = ""
    raw_csv: str = ""
    extra_data: dict[str, Any] = {}
    mode: str = "full"
    role: str = ""
    skip_steps: str = ""


class WorkflowRunResponse(BaseModel):
    workflow_id: str
    workflow_name: str
    status: str
    duration_seconds: Optional[float] = None
    message: str = ""


# --- async helpers ---

async def _run_workflow_task(
    name: str,
    company: str = "",
    ticker: str = "",
    raw_csv: str = "",
    extra_data: Optional[dict] = None,
    mode: str = "full",
    role: str = "",
    skip_steps: str = "",
    tenant_id: str = "default",
    user_info: dict | None = None,
) -> dict[str, Any]:
    data: dict[str, Any] = {"tenant_id": tenant_id}
    if company:
        ctx = SharedContext(company_name=company, current_period=datetime.now().strftime("%Y-%m"))
        data["shared_context"] = ctx.to_dict()
    if ticker:
        data["ticker"] = ticker
    if raw_csv:
        data["raw_csv"] = raw_csv
    if extra_data:
        extra_data.pop("tenant_id", None)
        data.update(extra_data)
    if mode:
        data["mode"] = mode

    args = type("Args", (), {
        "nexus_script": None,
        "mode": mode,
        "role": role or None,
        "skip_steps": skip_steps or None,
        "company": company or None,
        "ticker": ticker or None,
        "data": None,
        "force": False,
        "period": None,
        "tenant": tenant_id,
        "csv_filepath": (extra_data or {}).get("csv_filepath"),
        "tickers": (extra_data or {}).get("tickers"),
    })()

    workflow = create_workflow(name, args)
    skip_list = skip_steps.split(",") if skip_steps else None

    provider = TenantProvider.get_instance()
    provider.check_limits(tenant_id)

    result = await workflow.run(data, mode=mode, skip_steps=skip_list)
    context = result.context

    provider.register_workflow(tenant_id, context.workflow_id)
    tenant_store.put(tenant_id, context.workflow_id, {
        "workflow_name": context.workflow_name,
        "status": context.state.value,
        "completed_at": context.completed_at,
    })

    audit_trail.record(
        event_type="workflow_run",
        tenant_id=tenant_id,
        workflow_id=context.workflow_id,
        user_id=user_info.get("role") if user_info else None,
        data={"workflow_name": name, "mode": mode},
    )

    return {
        "workflow_id": context.workflow_id,
        "workflow_name": context.workflow_name,
        "status": context.state.value,
        "duration_seconds": context.duration_seconds,
        "message": context.error or "Workflow completed",
        "step_records": [
            {
                "step_id": r.step_id,
                "description": r.description,
                "status": r.status,
                "error": r.error,
            }
            for r in context.step_records
        ],
        "checkpoints": [
            {"gate": c.gate, "passed": c.passed, "message": c.message}
            for c in context.checkpoints
        ],
        "results": context.step_results,
        "execution_log": context.generate_log(),
        "completed_at": datetime.now().isoformat(),
    }


# --- API routes ---

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    recent = list(results_store.values())[-10:] if results_store else []
    html = _render("dashboard.html", {
        "request": request,
        "workflows": WORKFLOW_REGISTRY,
        "single_roles": SINGLE_ROLE_WORKFLOWS,
        "recent_results": reversed(recent),
        "result_count": len(results_store),
    })
    return HTMLResponse(content=html)


# ── Auth / Security ──────────────────────────────────────────────

@app.post("/api/auth/login")
async def auth_login(request: Request):
    body = await request.json()
    tenant_id = body.get("tenant_id", "default")
    role = body.get("role", "viewer")
    sub = body.get("sub", "user")

    provider = TenantProvider.get_instance()
    if not provider.get_tenant(tenant_id):
        provider.register_tenant(Tenant(tenant_id=tenant_id, name=tenant_id))

    token = _jwt.encode({"tenant_id": tenant_id, "role": role, "sub": sub})
    return {"access_token": token, "token_type": "bearer", "tenant_id": tenant_id, "role": role}


@app.post("/api/auth/api-keys")
async def create_api_key_endpoint(request: Request, user: dict = Depends(get_current_user)):
    body = await request.json()
    tenant_id = body.get("tenant_id", user.get("tenant_id", "default"))
    role = body.get("role", "viewer")
    label = body.get("label", "")
    key = create_api_key(tenant_id, role, label)
    audit_trail.record("api_key_created", tenant_id=tenant_id, user_id=user.get("role"))
    return {"api_key": key, "tenant_id": tenant_id, "role": role, "label": label}


@app.delete("/api/auth/api-keys/{key}")
async def revoke_api_key_endpoint(key: str, user: dict = Depends(get_current_user)):
    revoke_api_key(key)
    audit_trail.record("api_key_revoked", tenant_id=user.get("tenant_id", "default"), user_id=user.get("role"))
    return {"status": "revoked"}


# ── Multi-Tenancy ────────────────────────────────────────────────

@app.get("/api/tenants")
async def list_tenants(user: dict = Depends(require_role("operator"))):
    provider = TenantProvider.get_instance()
    return {"tenants": [{"tenant_id": t.tenant_id, "name": t.name, "plan": t.plan, "active": t.active} for t in provider.list_tenants()]}


@app.post("/api/tenants")
async def register_tenant(request: Request, user: dict = Depends(require_role("operator"))):
    body = await request.json()
    provider = TenantProvider.get_instance()
    tenant = Tenant(
        tenant_id=body["tenant_id"],
        name=body.get("name", body["tenant_id"]),
        plan=body.get("plan", "free"),
        features=body.get("features", ["basic"]),
        max_workflows=body.get("max_workflows", 10),
    )
    provider.register_tenant(tenant)
    audit_trail.record("tenant_created", tenant_id=tenant.tenant_id, user_id=user.get("role"))
    return {"status": "ok", "tenant": tenant.tenant_id}


@app.get("/api/tenants/{tenant_id}")
async def get_tenant(tenant_id: str, user: dict = Depends(require_role("analyst"))):
    provider = TenantProvider.get_instance()
    tenant = provider.get_tenant(tenant_id)
    if not tenant:
        raise HTTPException(404, "Tenant not found")
    return {"tenant_id": tenant.tenant_id, "name": tenant.name, "plan": tenant.plan, "features": tenant.features, "active": tenant.active}


@app.delete("/api/tenants/{tenant_id}")
async def delete_tenant(tenant_id: str, user: dict = Depends(require_role("admin"))):
    provider = TenantProvider.get_instance()
    provider.delete_tenant(tenant_id)
    audit_trail.record("tenant_deleted", tenant_id=tenant_id, user_id=user.get("role"))
    return {"status": "deleted"}


# ── Workflows ────────────────────────────────────────────────────

@app.get("/api/workflows")
async def list_workflows():
    return {
        "workflows": [
            {"name": k, "description": v}
            for k, v in WORKFLOW_REGISTRY.items()
        ],
        "single_roles": [
            {"name": k, "description": v}
            for k, v in SINGLE_ROLE_WORKFLOWS.items()
        ],
    }


@app.post("/api/workflows/{name}/run", response_model=WorkflowRunResponse)
async def run_workflow(name: str, req: WorkflowRunRequest, request: Request):
    if name not in WORKFLOW_REGISTRY and name not in SINGLE_ROLE_WORKFLOWS:
        return JSONResponse({"error": f"Unknown workflow: {name}"}, status_code=404)

    user = getattr(request.state, "user", {})
    tenant_id = user.get("tenant_id", "default")

    result = await _run_workflow_task(
        name=name,
        company=req.company,
        ticker=req.ticker,
        raw_csv=req.raw_csv,
        extra_data={**req.extra_data, "tenant_id": tenant_id},
        mode=req.mode,
        role=req.role,
        skip_steps=req.skip_steps,
        tenant_id=tenant_id,
        user_info=user,
    )
    results_store[result["workflow_id"]] = result

    return WorkflowRunResponse(
        workflow_id=result["workflow_id"],
        workflow_name=result["workflow_name"],
        status=result["status"],
        duration_seconds=result["duration_seconds"],
        message=result["message"],
    )


# ── Results ──────────────────────────────────────────────────────

@app.get("/api/results")
async def list_results(request: Request):
    user = getattr(request.state, "user", {})
    tenant_id = user.get("tenant_id", "default")
    user_role = user.get("role", "viewer")
    if user_role in ("admin", "operator"):
        return [
            {"workflow_id": r["workflow_id"], "workflow_name": r["workflow_name"],
             "status": r["status"], "completed_at": r.get("completed_at", "")}
            for r in results_store.values()
        ]
    return [
        {"workflow_id": r["workflow_id"], "workflow_name": r["workflow_name"],
         "status": r["status"], "completed_at": r.get("completed_at", "")}
        for r in results_store.values()
        if r.get("tenant_id", "default") == tenant_id
    ]


@app.get("/api/results/{workflow_id}")
async def get_result(workflow_id: str, request: Request):
    result = results_store.get(workflow_id)
    if not result:
        return JSONResponse({"error": "Not found"}, status_code=404)
    user = getattr(request.state, "user", {})
    if user.get("role") not in ("admin", "operator") and result.get("tenant_id", "default") != user.get("tenant_id", "default"):
        return JSONResponse({"error": "Forbidden"}, status_code=403)
    return result


@app.get("/results/{workflow_id}", response_class=HTMLResponse)
async def view_result(request: Request, workflow_id: str):
    result = results_store.get(workflow_id)
    if not result:
        return HTMLResponse("<h1>Not found</h1>", status_code=404)

    report_html = ""
    for step_id, step_result in result.get("results", {}).items():
        if isinstance(step_result, dict):
            report = step_result.get("report", "")
            handoff = step_result.get("handoff", "")
            if report:
                report_html += f"<div class='report'><h3>{step_id}</h3><pre>{report}</pre></div>"
            if handoff:
                report_html += f"<div class='handoff'><h4>Handoff</h4><pre>{handoff}</pre></div>"

    log_html = result.get("execution_log", "").replace("\n", "<br>")

    html = _render("result.html", {
        "request": request,
        "result": result,
        "report_html": report_html,
        "log_html": log_html,
    })
    return HTMLResponse(content=html)


# ── ML Integration ──────────────────────────────────────────────

@app.get("/api/ml")
async def ml_info():
    registry = ModelRegistry.get_instance()
    return {
        "models": [
            {"name": "LinearRegression", "description": "OLS linear regression (closed-form)"},
            {"name": "SimpleRegressor", "description": "Gradient descent regressor with L2 penalty"},
            {"name": "MovingAverageModel", "description": "Rolling window average forecast"},
            {"name": "ARIMAModel", "description": "ARIMA(p,d,q) time series forecasting"},
            {"name": "DecisionTree", "description": "Decision tree regressor"},
            {"name": "RandomForest", "description": "Bagged ensemble of decision trees"},
        ],
        "registered": registry.list(),
        "workflows": [
            {"name": "train-linear", "steps": 1, "description": "Train a linear regression model"},
            {"name": "predict", "steps": 1, "description": "Predict using a trained model"},
            {"name": "full-ml", "steps": 3, "description": "Train + predict + summary"},
            {"name": "ma-forecast", "steps": 2, "description": "Moving average forecast"},
            {"name": "train-arima", "steps": 1, "description": "Train ARIMA time series model"},
            {"name": "train-random-forest", "steps": 1, "description": "Train Random Forest model"},
        ],
    }


@app.get("/api/ml/models")
async def list_ml_models():
    registry = ModelRegistry.get_instance()
    return {"models": registry.list()}


@app.post("/api/ml/train")
async def train_model(request: Request, user: dict = Depends(require_role("operator"))):
    body = await request.json()
    model_name = body.get("model_name", "api_model")
    model_type = body.get("model_type", "linear")
    X = body.get("X", [])
    y = body.get("y", [])
    if not X or not y:
        return JSONResponse({"error": "X and y required"}, status_code=422)

    cls_map = {
        "linear": LinearRegression, "simple": SimpleRegressor,
        "arima": ARIMAModel, "dt": DecisionTree, "rf": RandomForest,
    }
    model_cls = cls_map.get(model_type, LinearRegression)
    model = model_cls(**body.get("model_params", {}))
    model.fit(X, y)
    ModelRegistry.get_instance().register(model_name, model, {
        "trained_at": datetime.utcnow().isoformat(),
        "model_type": model_type,
        "samples": len(X),
    })
    audit_trail.record("ml_model_trained", user_id=user.get("role"), data={"model_name": model_name, "model_type": model_type})
    return {"status": "ok", "model_name": model_name, "model_type": model_type, "samples": len(X)}


@app.post("/api/ml/predict")
async def predict_model(request: Request):
    body = await request.json()
    model_name = body.get("model_name", "api_model")
    X_pred = body.get("X", [])
    model = ModelRegistry.get_instance().get(model_name)
    if not model:
        return JSONResponse({"error": f"Model '{model_name}' not found"}, status_code=404)
    predictions = model.predict(X_pred)
    return {"status": "ok", "model_name": model_name, "predictions": predictions, "count": len(predictions)}


# ── Compliance ─────────────────────────────────────────────────

@app.get("/api/compliance/audit")
async def query_audit(
    request: Request,
    tenant_id: str = "",
    event_type: str = "",
    limit: int = 100,
    user: dict = Depends(require_role("operator")),
):
    tid = tenant_id or user.get("tenant_id", "default")
    events = audit_trail.query(tenant_id=tid, event_type=event_type or None, limit=limit)
    return {
        "tenant_id": tid,
        "total": len(events),
        "events": [
            {"event_id": e.event_id, "event_type": e.event_type, "step_id": e.step_id,
             "workflow_id": e.workflow_id, "timestamp": e.timestamp, "data": e.data}
            for e in events
        ],
    }


@app.get("/api/compliance/report")
async def compliance_report(
    request: Request,
    tenant_id: str = "",
    user: dict = Depends(require_role("operator")),
):
    tid = tenant_id or user.get("tenant_id", "default")
    report = compliance_reports.generate_summary(tid)
    return report


@app.get("/api/compliance/report/{workflow_id}")
async def workflow_compliance_report(workflow_id: str, user: dict = Depends(require_role("operator"))):
    report = compliance_reports.generate_workflow_report(workflow_id)
    return report


@app.post("/api/compliance/retention")
async def set_retention_policy(request: Request, user: dict = Depends(require_role("admin"))):
    body = await request.json()
    tenant_id = body.get("tenant_id", "default")
    days = body.get("retention_days", 365)
    retention_policy.set_policy(tenant_id, days)
    audit_trail.record("retention_policy_set", tenant_id=tenant_id, user_id=user.get("role"), data={"days": days})
    return {"status": "ok", "tenant_id": tenant_id, "retention_days": days}


@app.post("/api/compliance/retention/enforce")
async def enforce_retention(user: dict = Depends(require_role("admin"))):
    result = retention_policy.enforce()
    audit_trail.record("retention_enforced", user_id=user.get("role"), data=result)
    return {"status": "ok", "purged": result}


@app.post("/api/compliance/export")
async def export_audit(request: Request, user: dict = Depends(require_role("operator"))):
    body = await request.json()
    filepath = body.get("filepath", "compliance_export.json")
    tenant_id = body.get("tenant_id", user.get("tenant_id", "default"))
    count = audit_trail.export_json(filepath, tenant_id=tenant_id)
    audit_trail.record("audit_exported", tenant_id=tenant_id, user_id=user.get("role"), data={"filepath": filepath, "count": count})
    return {"status": "ok", "filepath": filepath, "events_exported": count}


# ── Trading: Order Management ─────────────────────────────────────

_order_manager = OrderManager()


@app.post("/api/trading/orders")
async def submit_order(request: Request, user: dict = Depends(require_role("operator"))):
    body = await request.json()
    side = OrderSide[body["side"].upper()]
    otype = OrderType[body["type"].upper()]
    order = _order_manager.submit(
        ticker=body["ticker"], side=side, order_type=otype,
        quantity=float(body["quantity"]), price=float(body["price"]) if body.get("price") else None,
        stop_price=float(body["stop_price"]) if body.get("stop_price") else None,
        tenant_id=user.get("tenant_id", "default"), user_id=user.get("sub"),
        tags=body.get("tags", {}),
    )
    return {"order_id": order.order_id, "status": order.status.value, "ticker": order.ticker,
            "side": order.side.value, "quantity": order.quantity, "price": order.price}


@app.get("/api/trading/orders")
async def list_orders(request: Request, ticker: str = "", status: str = ""):
    user = getattr(request.state, "user", {})
    status_filter = OrderStatus[status.upper()] if status else None
    orders = _order_manager.get_orders(
        ticker=ticker or None, status=status_filter,
        tenant_id=user.get("tenant_id", "default"),
    )
    return {"orders": [{"order_id": o.order_id, "ticker": o.ticker, "side": o.side.value,
                        "type": o.order_type.value, "quantity": o.quantity,
                        "filled_quantity": o.filled_quantity, "status": o.status.value,
                        "avg_price": o.avg_fill_price} for o in orders]}


@app.post("/api/trading/orders/{order_id}/fill")
async def fill_order(order_id: str, request: Request, user: dict = Depends(require_role("operator"))):
    body = await request.json()
    fill = _order_manager.fill(order_id, float(body["quantity"]), float(body["price"]), fee=float(body.get("fee", 0)))
    return {"fill_id": fill.fill_id, "order_id": fill.order_id, "quantity": fill.quantity,
            "price": fill.price, "status": _order_manager.get_order(order_id).status.value}


@app.post("/api/trading/orders/{order_id}/cancel")
async def cancel_order(order_id: str, user: dict = Depends(require_role("operator"))):
    order = _order_manager.cancel(order_id)
    return {"order_id": order_id, "status": order.status.value if order else "not_found"}


# ── Trading: Portfolio / Risk ────────────────────────────────────

_portfolio = Portfolio()
_risk_manager = RiskManager(_portfolio)


@app.get("/api/trading/portfolio")
async def get_portfolio(request: Request):
    user = getattr(request.state, "user", {})
    prices_raw = request.query_params.get("prices", "{}")
    prices = json.loads(prices_raw) if prices_raw != "{}" else {}
    return _portfolio.snapshot(prices)


@app.post("/api/trading/portfolio/trade")
async def execute_trade(request: Request, user: dict = Depends(require_role("operator"))):
    body = await request.json()
    side = OrderSide[body["side"].upper()]
    _portfolio.execute_fill(
        ticker=body["ticker"], side=side, quantity=float(body["quantity"]),
        price=float(body["price"]), fee=float(body.get("fee", 0)),
    )
    return _portfolio.snapshot({})


@app.get("/api/trading/risk/check")
async def check_risk(request: Request, ticker: str = "", quantity: float = 0, price: float = 0):
    prices_raw = request.query_params.get("prices", "{}")
    prices = json.loads(prices_raw) if prices_raw != "{}" else {ticker: price}
    side = OrderSide[request.query_params.get("side", "buy").upper()]
    warnings = _risk_manager.check_order_risk(ticker, side, quantity, price, prices)
    return {"warnings": warnings, "pass": len(warnings) == 0}


@app.post("/api/trading/risk/stop-loss")
async def set_stop_loss(request: Request, user: dict = Depends(require_role("operator"))):
    body = await request.json()
    _risk_manager.set_stop_loss(body["ticker"], float(body["price"]))
    return {"status": "ok", "ticker": body["ticker"], "stop_price": body["price"]}


@app.post("/api/trading/risk/rebalance")
async def rebalance_portfolio(request: Request, user: dict = Depends(require_role("operator"))):
    body = await request.json()
    prices = body.get("prices", {})
    target = body.get("target_alloc", {})
    orders = _risk_manager.rebalance(target, prices, _order_manager)
    return {"orders": [{"order_id": o.order_id, "ticker": o.ticker, "side": o.side.value,
                        "quantity": o.quantity, "status": o.status.value} for o in orders]}


@app.post("/api/trading/risk/var")
async def compute_var(request: Request):
    body = await request.json()
    returns = body.get("returns", [])
    confidence = body.get("confidence", 0.95)
    var_result = _risk_manager.compute_var(returns, confidence, portfolio_value=body.get("portfolio_value"))
    return {"var": round(var_result, 4), "confidence": confidence, "method": body.get("method", "historical")}


# ── Backtesting ──────────────────────────────────────────────────

_backtest_engine = BacktestEngine()


@app.post("/api/backtest/run")
async def run_backtest(request: Request, user: dict = Depends(require_role("operator"))):
    body = await request.json()
    data = body.get("data", {})
    tickers = body.get("tickers", [])
    initial_capital = float(body.get("initial_capital", 100000.0))

    bt = BacktestEngine(initial_capital=initial_capital)
    signals = body.get("signals", [])
    if signals:
        result = bt.run_with_signals(signals, data, tickers)
    else:
        def dummy_strategy(day, d, pf, rm, om):
            return body.get("strategy_signals", [])
        result = bt.run(dummy_strategy, data, tickers)
    audit_trail.record("backtest_run", tenant_id=user.get("tenant_id", "default"), user_id=user.get("role"))
    return result.to_dict()


# ── Feature Engineering ──────────────────────────────────────────

_feature_pipeline = FeaturePipeline()


@app.post("/api/features/compute")
async def compute_features(request: Request):
    body = await request.json()
    close = body.get("close", [])
    high = body.get("high")
    low = body.get("low")
    fp = FeaturePipeline()
    for feat in body.get("features", ["sma_20", "rsi_14", "macd", "bollinger_20"]):
        if feat.startswith("sma_"):
            fp.add_sma(window=int(feat.split("_")[1]), name=feat)
        elif feat.startswith("ema_"):
            fp.add_ema(window=int(feat.split("_")[1]), name=feat)
        elif feat.startswith("rsi_"):
            fp.add_rsi(window=int(feat.split("_")[1]))
        elif feat == "macd":
            fp.add_macd()
        elif feat.startswith("bollinger_"):
            fp.add_bollinger(window=int(feat.split("_")[1]))
        elif feat == "atr":
            fp.add_atr()
        elif feat == "stochastic":
            fp.add_stochastic()
    features = fp.compute(close, high, low)
    return {"features": {k: [round(v, 4) for v in vals] for k, vals in features.items()},
            "count": len(close)}


# ── Persistence ──────────────────────────────────────────────────

_sqlite_store: SQLiteStore | None = None


def _get_store() -> SQLiteStore | None:
    global _sqlite_store
    if _sqlite_store is None:
        try:
            _sqlite_store = SQLiteStore()
        except Exception:
            return None
    return _sqlite_store


@app.get("/api/persistence/status")
async def persistence_status():
    store = _get_store()
    if store and hasattr(store, "query"):
        return {"status": "connected", "backend": "sqlite"}
    return {"status": "unavailable", "backend": "memory"}


@app.get("/api/persistence/{table}")
async def query_persistence(table: str, limit: int = 50, tenant_id: str = ""):
    store = _get_store()
    if not store:
        return JSONResponse({"error": "Persistence not available"}, status_code=503)
    filters = {}
    if tenant_id:
        filters["tenant_id"] = tenant_id
    if table == "audit":
        filters = filters or None
    rows = store.query(table, filters=filters if filters else None, limit=limit)
    return {"table": table, "rows": rows, "count": len(rows)}


# ── Module info endpoints ───────────────────────────────────────────

@app.get("/api/data-pipeline")
async def data_pipeline_info():
    return {
        "source": "src.data.pipeline.DataPipeline",
        "languages": ["Python"],
        "cache": "In-memory with TTL (default: 300s)",
        "methods": [
            "from_csv — ingest from CSV file or text",
            "from_json — ingest from JSON file or dict",
            "from_dir — batch-load all CSVs in a directory",
            "from_api — fetch via financialdatasets.ai API",
            "generate_synthetic — GBM synthetic price generation",
            "to_dataframe — convert pipeline result to pandas DataFrame",
        ],
        "workflows": [
            {"name": "ingest-csv", "steps": 1, "description": "Parse CSV file into normalized format"},
            {"name": "generate-synthetic", "steps": 1, "description": "Generate synthetic market data"},
            {"name": "full-data-ingest", "steps": 4, "description": "CSV + synthetic + API + summary"},
        ],
        "gateway": {"rate_limiting": "SlidingWindow (120 req/min)", "caching": "RequestCache (30s TTL)"},
        "auth": {"methods": ["JWT Bearer tokens", "X-API-Key header"], "roles": ["admin", "operator", "analyst", "viewer"]},
        "compliance": {"audit_trail": True, "retention_policy": True, "export": True},
    }


@app.get("/api/finllm")
async def finllm_info():
    return {
        "models": [
            {
                "name": "FinChat-XS",
                "parameters": "360M",
                "purpose": "Financial conversational Q&A",
                "base_model": "HuggingFaceTB/SmolLM2-360M-Instruct",
                "huggingface": "oopere/FinChat-XS",
                "technique": "LoRA fine-tuning (r=4, alpha=16) on Sujet-Finance-Instruct-177k",
                "limitations": [
                    "Knowledge cutoff from base model",
                    "May lack nuance on complex topics",
                    "Not certified financial advice",
                ],
                "workflow": "finllm-chat",
            },
            {
                "name": "Llama-FinSent-S",
                "parameters": "~740M (26% pruned from 1B)",
                "purpose": "Financial sentiment analysis",
                "base_model": "meta-llama/Llama-3.2-1B",
                "huggingface": "oopere/Llama-FinSent-S",
                "technique": "Structured width pruning (MLP_GLU) + fine-tuning",
                "benchmarks": {
                    "size_reduction": "26%",
                    "ifeval_improvement": "50%",
                    "musr_improvement": "400%",
                },
                "workflow": "finllm-sentiment",
            },
        ],
        "workflows": [
            {"name": "finllm-chat", "description": "Single-step: financial Q&A via FinChat-XS", "input": '{"query": "What are ETFs?"}'},
            {"name": "finllm-sentiment", "description": "Single-step: sentiment analysis via Llama-FinSent-S", "input": '{"text": "Apple beat earnings by 8%"}'},
            {"name": "finllm-analysis", "description": "Two-step: chat + sentiment combined", "input": '{"query": "Explain bonds"}'},
        ],
        "source": "https://github.com/peremartra/FinLLMOpt",
        "license": "Apache-2.0",
    }


@app.get("/api/quant")
async def quant_info():
    return {
        "library": "stochastic-rs", "version": "2.2.0", "language": "Rust (PyO3 bindings)",
        "models": [
            {"name": "GBM", "params": ["mu", "sigma", "n", "x0", "t"], "workflow": "monte-carlo"},
            {"name": "Heston", "params": ["mu", "theta", "kappa", "xi", "rho", "v0"], "workflow": "monte-carlo"},
            {"name": "SABR", "params": ["alpha", "beta", "rho", "nu"], "workflow": "monte-carlo"},
            {"name": "OU", "params": ["mu", "sigma", "theta"], "workflow": "monte-carlo"},
            {"name": "CIR", "params": ["mu", "sigma", "theta"], "workflow": "monte-carlo"},
        ],
        "option_pricing": [
            {"name": "Black-Scholes-Merton", "greek": ["delta", "gamma", "vega", "theta", "rho", "vanna", "charm"]},
            {"name": "Heston", "greek": ["call", "put"]},
            {"name": "SABR", "greek": ["price", "call", "put"]},
        ],
        "risk_metrics": ["VaR", "CVaR", "Max/Avg Drawdown", "Bipower Variation", "Volatility", "Sharpe Ratio"],
        "capabilities": "120+ stochastic processes, option pricing, risk metrics, statistics, fixed income, copulas, MLE calibration",
        "workflows": [
            {"name": "monte-carlo", "description": "Monte Carlo simulation using any supported process"},
            {"name": "option-pricing", "description": "Price options via BSM, Heston, or SABR"},
            {"name": "risk-analysis", "description": "Compute risk metrics from price/return series"},
            {"name": "full-quant", "description": "End-to-end quant analysis: risk + MC + options + report"},
        ],
        "documentation": "https://github.com/ghulshe/rust-quant",
    }


@app.get("/api/optimization")
async def optimization_info():
    return {
        "engine": "quant-engine", "language": "Rust", "binary": "bin/quant-engine", "version": "0.1.0",
        "methods": [
            {"name": "Markowitz Max Sharpe", "params": ["expected_returns", "covariance", "risk_free_rate"], "description": "Maximum Sharpe ratio portfolio", "workflow": "portfolio-optimization"},
            {"name": "Markowitz Min Variance", "params": ["expected_returns", "covariance"], "description": "Minimum variance portfolio", "workflow": "portfolio-optimization"},
            {"name": "Efficient Frontier", "params": ["expected_returns", "covariance", "num_points"], "description": "Full efficient frontier", "workflow": "efficient-frontier"},
            {"name": "Risk Parity", "params": ["covariance"], "description": "Equal risk contribution", "workflow": "portfolio-optimization"},
            {"name": "Black-Litterman", "params": ["market_caps", "covariance", "views"], "description": "Posterior optimization with views", "workflow": "portfolio-optimization"},
        ],
        "workflows": [
            {"name": "portfolio-optimization", "steps": 1, "description": "Single method optimization"},
            {"name": "efficient-frontier", "steps": 1, "description": "Efficient frontier curve"},
            {"name": "full-optimization", "steps": 5, "description": "Max Sharpe + Min Var + Risk Parity + Frontier + Compare"},
        ],
    }


@app.get("/api/backtest")
async def backtest_info():
    return {
        "strategies": [
            {"name": "equal_weight", "description": "Equal weight rebalancing (1/N)"},
            {"name": "momentum", "description": "Top momentum performers over 60-day lookback"},
            {"name": "mean_reversion", "description": "Mean reversion over 20-day lookback"},
            {"name": "fixed", "description": "User-provided fixed weights"},
        ],
        "workflows": [
            {"name": "run-backtest", "steps": 1, "description": "Run a single strategy backtest"},
            {"name": "optimize-and-backtest", "steps": 4, "description": "Optimize portfolio weights then backtest"},
        ],
        "metrics": ["Total Return", "Annualized Return", "Sharpe Ratio", "Sortino Ratio", "Max Drawdown", "Final Value", "Number of Trades", "Equity Curve"],
        "engine": "src.backtesting (Portfolio + TradeExecutor + PerformanceMetricsCalculator)",
    }
