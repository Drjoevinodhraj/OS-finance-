# QuantWise — System Architecture & Technology Stack

## Overview

QuantWise is a **multi-agent AI trading analysis platform** that orchestrates 19 AI personas (value investors, quants, macro analysts) through a LangGraph pipeline to produce consensus-driven stock analysis. The system combines a Rust quant engine, a FastAPI backend, two frontend clients, and integrations with ThirdFi (DeFi index funds) and the BNB Chain AI Toolkit.

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                               QUANTWISE SYSTEM                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌────────────────────────┐     ┌─────────────────────────────────────────┐│
│  │  REACT/VITE FRONTEND   │     │  NEXT.JS FRONTEND (separate)            ││
│  │  app/frontend/         │     │  frontend/                              ││
│  │  - Modern dashboard    │     │  - Alternative UI                       ││
│  │  - Flow builder        │     │  - Talks to Orchestrator API            ││
│  │  - Agent personas      │     └──────────────────┬──────────────────────┘│
│  │  - Quant analysis      │                        │                       │
│  │  - ThirdFi + BNB       │                        │                       │
│  └──────────┬─────────────┘                        │                       │
│             │ HTTP (localhost:5173)                 │ HTTP                  │
│             ▼                                       ▼                       │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                   FASTAPI BACKEND (app/backend/)                      │  │
│  │   Title: QuantWise API v0.1.0   Port: 8000    DB: SQLite            │  │
│  │                                                                       │  │
│  │  ┌──────────────┐ ┌──────────────┐ ┌───────────────────────────────┐│  │
│  │  │ Agent Routes  │ │ Data Routes  │ │ Integration Routes             ││  │
│  │  │ /quantwise/*  │ │ /flows/*     │ │ /api/thirdfi/*  (5 endpoints) ││  │
│  │  │ /api/quant/*  │ │ /api-keys/*  │ │ /api/defi-intelligence/* (7 endpts) ││  │
│  │  │ /api/backtest │ │ /storage/*   │ └───────────────────────────────┘│  │
│  │  │ /api/optimize │ │ /ollama/*    │                                  │  │
│  │  │ /api/finllm   │ │ /language-   │  Total: 56 API endpoints         │  │
│  │  └──────┬───────┘ │   models/*    │  16 route groups                 │  │
│  │         │         └──────────────┘                                   │  │
│  │         ▼                                                            │  │
│  │  ┌────────────────────────────────────────────────────────────────┐  │  │
│  │  │              LANGGRAPH AGENT PIPELINE (src/)                   │  │  │
│  │  │                                                                │  │  │
│  │  │  start_node ─► 17 Analyst Agents ─► Risk Manager ─► PM ─► Done │  │  │
│  │  │               (parallel analysis)   (vol adj.)  (decision)     │  │  │
│  │  └────────────────────────────────────────────────────────────────┘  │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                             │                                              │
│              ┌──────────────┼──────────────┐                              │
│              ▼              ▼              ▼                               │
│  ┌────────────────┐ ┌────────────┐ ┌──────────────┐                      │
│  │ RUST QUANT     │ │ THIRDFI    │ │ BNB TOOLKIT  │                      │
│  │ ENGINE         │ │ (cloned)   │ │ (cloned)     │                      │
│  │ quant_engine/  │ │ thirdfi/   │ │ defi-intelligence/ │                      │
│  │ - Markowitz    │ │ - Solidity │ │ - 200 agents  │                      │
│  │ - Risk Parity  │ │ - DeFi     │ │ - MCP servers │                      │
│  │ - Black-Litter │ │   funds    │ │ - ERC-8004    │                      │
│  │ - Efficient Fr │ └────────────┘ └──────────────┘                      │
│  └────────────────┘                                                       │
│                                                                           │
│  ┌────────────────────────────────────────────────────────────────────┐   │
│  │                    DATA LAYER                                      │   │
│  │  - Financial Datasets API (financialdatasets.ai) — prices,         │   │
│  │    fundamentals, news, insider trades                              │   │
│  │  - SQLite (app/backend/quantwise.db) — flows, runs, cycles, keys  │   │
│  │  - 14 LLM providers — OpenAI, Anthropic, Groq, DeepSeek, Google,  │   │
│  │    Ollama, OpenRouter, xAI/Grok, GigaChat, Azure, etc.            │   │
│  └────────────────────────────────────────────────────────────────────┘   │
│                                                                           │
│  ┌────────────────────────────────────────────────────────────────────┐   │
│  │                    V2 PIPELINE (Work in Progress)                   │   │
│  │  v2/ — Quantitative signal pipeline replacing personality agents   │   │
│  │  Data → Signals → Features → Portfolio → Risk → Execution          │   │
│  │  - CPCV validation, PBO, transaction costs from day one            │   │
│  └────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. LangGraph Agent Pipeline

The core analysis engine. 19 agents configured as a directed graph:

| Component | File | Purpose |
|-----------|------|---------|
| State definition | `src/graph/state.py` | `AgentState` TypedDict — messages, data, metadata |
| Graph builder | `src/main.py` | `create_workflow()` — sequential agent chain |
| Web graph builder | `app/backend/services/graph.py` | Dynamic graph from React Flow JSON |
| 17 Analyst agents | `src/agents/*.py` | Each agent: fetch data → analyze → LLM → signal |
| Risk Manager | `src/agents/risk_manager.py` | Volatility-adjusted position limits |
| Portfolio Manager | `src/agents/portfolio_manager.py` | Final trade decisions from all signals |
| LLM wrapper | `src/utils/llm.py` | `call_llm()` — routes to any of 14 providers |
| API tools | `src/tools/api.py` | Price, financials, news, insider trade fetchers |

#### Execution Flow

```
User Request (tickers, portfolio, config)
    │
    ▼
start_node — initializes state with request data
    │
    ├─── warren_buffett_agent  ──── signal {ticker, direction, confidence, reasoning}
    ├─── ben_graham_agent      ──── signal
    ├─── cathie_wood_agent     ──── signal
    ├─── ... (17 total)        ──── signal
    │
    ▼
risk_management_agent — reads all signals, computes vol-adjusted max positions
    │
    ▼
portfolio_manager — LLM decides final {ticker: {action, quantity}} from signals + limits
    │
    ▼
Final decision output
```

Each agent runs sequentially in graph order (determined by edges in the web UI or hardcoded in CLI mode). All 17 analyst signals (each with `signal: bullish/bearish/neutral`, `confidence: 0-100`, `reasoning: text`) are passed to the Portfolio Manager.

**Key design decision**: No explicit voting/consensus. The Portfolio Manager LLM receives all 17 signals and makes a holistic decision, incorporating position limits from the Risk Manager.

### 2. Rust Quant Engine

| Feature | Implementation | File |
|---------|---------------|------|
| Mean-variance optimization | Gaussian elimination matrix inversion | `quant_engine/src/markowitz.rs` |
| Efficient Frontier | Num_points parameter, scales to 100+ points | `quant_engine/src/markowitz.rs` |
| Risk Parity | Iterative optimization | `quant_engine/src/markowitz.rs` |
| Black-Litterman | Absolute/relative views with tau scaling | `quant_engine/src/markowitz.rs` |
| Portfolio Statistics | Return, vol, Sharpe, risk contributions | `quant_engine/src/markowitz.rs` |
| Distributional Stats | Mean, std, skewness, kurtosis, quantiles | `quant_engine/src/stats.rs` |

**Integration**: FastAPI routes serialize JSON → `subprocess.run()` → Rust binary parses stdin → returns JSON result. Currently uses hardcoded 10-stock universe (AAPL, MSFT, GOOGL, AMZN, META, NVDA, TSLA, JPM, V, JNJ).

### 3. FastAPI Backend (app/backend/)

- **Framework**: FastAPI 0.104+ with Pydantic v2
- **Database**: SQLite via SQLAlchemy 2.0 (4 tables: flows, flow_runs, flow_run_cycles, api_keys)
- **Total endpoints**: 56 across 16 route groups
- **SSE streaming**: `/quantwise/run` and `/quantwise/backtest` stream progress events
- **CORS**: Configured for `localhost:5173`

### 4. Frontend (app/frontend/)

- **Framework**: React 18 + Vite + TypeScript
- **Styling**: Tailwind CSS + shadcn/ui components
- **Icons**: lucide-react
- **Key pages**: Dashboard, Quant Analysis, Backtesting, Optimization, FinLLM Chat, ThirdFi Funds, DeFi Intelligence Explorer

### 5. External Integrations

| Integration | Type | Read-only? | Data Source |
|-------------|------|------------|-------------|
| ThirdFi | Cloned repo (`thirdfi/`) | ✅ | Deploy JSONs → mock fund data |
| BNB Chain Toolkit | Cloned repo (`defi-intelligence/`) | ✅ | Agent JSONs, package.json, bsc.address |
| Financial Datasets API | External API | ✅ | Real-time prices, fundamentals, news |

---

## Technology Stack

### Backend

| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.11+ | Primary language |
| FastAPI | 0.104+ | REST API framework |
| LangGraph | 0.2.56 | Agent orchestration |
| LangChain | 0.3.7 | LLM abstraction |
| SQLAlchemy | 2.0+ | ORM |
| SQLite | 3.x | Local database |
| Pydantic | 2.4+ | Data validation |
| httpx | 0.27+ | Async HTTP client |
| matplotlib | 3.9+ | Chart generation |
| scipy | 1.11+ | Scientific computing |

### Agent LLM Providers (14 supported)

OpenAI, Anthropic, Groq, DeepSeek, Google Gemini, Ollama (local), OpenRouter, Kimi, xAI/Grok, GigaChat, Azure OpenAI, and 3 more.

### Frontend

| Technology | Version | Purpose |
|------------|---------|---------|
| React | 18.3 | UI framework |
| TypeScript | 5.4 | Type safety |
| Vite | 5.x | Build tool |
| Tailwind CSS | 3.4 | Styling |
| lucide-react | 0.400 | Icons |
| sonner | 1.5 | Toasts |

### Quant Engine

| Technology | Version | Purpose |
|------------|---------|---------|
| Rust | 1.70+ | Numerical optimization |
| ndarray | 0.16 | Matrix operations |
| serde/serde_json | 1 | Serialization |

### Infrastructure

| Component | Current | Production Target |
|-----------|---------|-------------------|
| Database | SQLite (local) | PostgreSQL |
| Caching | None | Redis |
| Queue | None | Celery/RabbitMQ |
| Containerization | None | Docker + Docker Compose |
| Deployment | Local dev | Cloud (AWS/GCP) |
| CI/CD | None | GitHub Actions |
| Monitoring | None | Prometheus + Grafana |

---

## Key Architectural Decisions

1. **Multi-agent over single LLM call** — 19 specialized agents produce better analysis than one monolithic prompt. Each agent has domain-specific tools and personas.

2. **LangGraph over custom orchestration** — Leverages LangChain ecosystem for state management, streaming, and tool integration.

3. **Rust for quant engine** — Performance-critical matrix operations (Markowitz, efficient frontier) benefit from SIMD and zero-cost abstractions. Python would be 10-100x slower.

4. **SQLite for development** — Zero-config, portable. Production would migrate to PostgreSQL for concurrency and analytical queries.

5. **SSE streaming for long-running operations** — Backtests and agent runs take 30s+ minutes; SSE allows real-time progress without WebSocket complexity.

6. **Cloned repos as data sources** — ThirdFi and DeFi Intelligence are read-only file reads. No RPC/on-chain calls. This keeps the system self-contained for demo/development.

7. **Two frontends** — The React/Vite app (`app/frontend/`) is the primary UI. The Next.js app (`frontend/`) was an earlier iteration that talks to a separate Orchestrator API.
