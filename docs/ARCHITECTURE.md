# AI Hedge Fund — Platform Architecture

> **Intelligent Workflow Orchestrator** combining multi-agent AI, Rust-quant simulation, and FinLLMOpt models into a unified financial analysis platform.

---

## 1. High-Level Architecture

```mermaid
graph TB
    subgraph "Frontend Layer"
        NX["Next.js Dashboard<br/>Port 3000"]
        HTML["FastAPI HTML Templates<br/>Port 8000"]
    end

    subgraph "API Layer"
        FA["FastAPI REST API<br/>16 workflow endpoints"]
        CLI["Python CLI<br/>orchestrator command"]
    end

    subgraph "Orchestration Engine"
        WF["Workflow Engine<br/>Saga Pattern"]
        ST["Step Executor<br/>AgentStep / PythonStep / FinanceStep"]
        CP["Checkpoint System<br/>4 Quality Gates"]
        CC["Saga Compensator<br/>Reverse-order rollback"]
    end

    subgraph "Agent Ecosystem"
        HF["Hedge Fund Agents<br/>21 LangChain Agents"]
        FL["FinLLMOpt Models<br/>FinChat-XS + Llama-FinSent-S"]
        QR["Quant Engine<br/>stochastic-rs (Rust)"]
        AR["Finance Roles<br/>Revenue, Controller, FP&A, COGS, OpEx"]
    end

    subgraph "Infrastructure"
        PHP["PHP Nexus Bridge<br/>Finance operations"]
        CSV["CSV / JSON Data Sources"]
        HF_WEIGHTS["~/.cache/huggingface<br/>Model Weights"]
    end

    NX -->|"/api/* proxy"| FA
    HTML --> FA
    CLI --> WF
    FA --> WF
    WF --> ST
    ST -->|"success"| CP
    ST -->|"failure"| CC
    ST --> HF
    ST --> FL
    ST --> QR
    ST --> AR
    HF --> PHP
    FL --> HF_WEIGHTS
    AR --> CSV
    QR --> CSV
```

---

## 2. Workflow Engine — Saga Pattern

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> RUNNING: workflow.run()
    RUNNING --> STEP_ACTIVE: execute step N
    STEP_ACTIVE --> CHECKPOINT: step completes
    CHECKPOINT --> RUNNING: checkpoint passed → step N+1
    CHECKPOINT --> PAUSED: checkpoint warning
    CHECKPOINT --> HALTED: checkpoint failed
    PAUSED --> RUNNING: resolve & resume
    RUNNING --> COMPLETED: all steps done
    RUNNING --> FAILED: step error
    FAILED --> COMPENSATING: Saga rollback
    COMPENSATING --> COMPENSATED: all reversed
    HALTED --> [*]
    COMPLETED --> [*]

    note right of RUNNING
        Modes: full | single-role | partial
        Flags: --force, --skip-steps
    end note
```

---

## 3. Quant Engine — stochastic-rs Integration

```mermaid
graph LR
    subgraph "Python Adapter Layer"
        MC["monte_carlo_agent"]
        OP["option_pricing_agent"]
        RM["risk_metrics_agent"]
    end

    subgraph "stochastic-rs (Rust via PyO3)"
        GBM["Geometric Brownian Motion"]
        HESTON["Heston Stochastic Volatility"]
        SABR["SABR Model"]
        OU["Ornstein-Uhlenbeck"]
        CIR["CIR Process"]
        BSM["Black-Scholes-Merton"]
    end

    subgraph "Risk Analytics"
        VAR["VaR / CVaR"]
        DD["Drawdown Stats"]
        BV["Bipower Variation"]
        SHARPE["Sharpe Ratio"]
    end

    MC --> GBM
    MC --> HESTON
    MC --> SABR
    MC --> OU
    MC --> CIR
    OP --> BSM
    OP --> HESTON
    OP --> SABR
    RM --> VAR
    RM --> DD
    RM --> BV
    RM --> SHARPE
```

**Capabilities**: 120+ stochastic processes, SIMD-optimized Rust core, parallel path sampling via `sample_par()`, MLE calibration engine, copula modeling, fixed income yield curves.

---

## 4. AI Finance Team — Role Pipeline

```mermaid
graph TB
    subgraph "Input"
        CSV_RAW["Raw CSV Data"]
        JSON_CFG["Configuration<br/>Budget, Period, Industry"]
    end

    subgraph "Pipeline (6-8 Steps)"
        INIT["Step 0: Init & Validation"]
        DI["Step 1: Data Intake<br/>Parse, validate, classify"]
        RA["Step 2: Revenue Analyst<br/>Growth rates, spike flags<br/>Top-10 drivers, by product/region"]
        FC["Step 3: Financial Controller<br/>3-level certification<br/>Materiality, variance, audit trail"]
        SENT["Step 3b: FinSent<br/>Sentiment analysis"]
        CHAT["Step 3c: FinChat<br/>Narrative generation"]
        RG["Step 4: Report Generator<br/>Executive summary, slides"]
        DEL["Step 5: Delivery<br/>Package markdown + JSON"]
    end

    subgraph "Output"
        REPORT["Markdown Report"]
        JSON_OUT["Structured JSON"]
        LOG["Execution Log"]
    end

    CSV_RAW --> INIT
    JSON_CFG --> INIT
    INIT --> DI
    DI --> RA
    RA --> FC
    FC --> SENT
    SENT --> CHAT
    CHAT --> RG
    RG --> DEL
    DEL --> REPORT
    DEL --> JSON_OUT
    DEL --> LOG
```

---

## 5. Execution Modes

| Mode | Command | Behavior |
|------|---------|----------|
| **Full** | `--mode full` | Runs all steps end-to-end |
| **Single Role** | `--mode single-role --role revenue-analyst` | Executes exactly one role |
| **Partial** | `--skip-steps report-generator,delivery` | Skips specified steps |

---

## 6. Technology Stack

```
┌─────────────────────────────────────────────────────┐
│                   Next.js (TypeScript)              │
│                   Tailwind CSS, TanStack Query       │
├─────────────────────────────────────────────────────┤
│               FastAPI (Python 3.9+)                  │
│               Jinja2 Templates                       │
├─────────────────────────────────────────────────────┤
│   Saga Orchestrator  │  stochastic-rs (Rust)        │
│   4 Quality Gates    │  120+ Processes              │
│   Checkpoint System  │  BSM / Heston / SABR         │
│   Auto-compensation  │  VaR / CVaR / Drawdown       │
├─────────────────────────────────────────────────────┤
│  FinChat-XS (360M)  │  Llama-FinSent-S (~740M)     │
│  LoRA fine-tuned    │  Pruned 26% from 1B          │
│  Financial Q&A      │  Sentiment Analysis           │
├─────────────────────────────────────────────────────┤
│  LangChain Agents   │  PHP Nexus Bridge             │
│  Google Generative AI│  Finance Operations           │
│  21 Agent Models    │  Composer Dependencies         │
├─────────────────────────────────────────────────────┤
│         PyTorch 2.8  │  HuggingFace Transformers     │
│         NumPy        │  Pandas                       │
└─────────────────────────────────────────────────────┘
```

---

## 7. Available Workflows (16 Total)

### AI Finance
| Workflow | Steps | Description |
|----------|-------|-------------|
| `ai-finance-team` | 6 | Revenue → Controller → Report → Delivery |
| `ai-finance-team-finllm` | 8 | Above + FinSent + FinChat narrative |
| `revenue-analyst` | 1 | Single role execution |
| `financial-controller` | 1 | Single role execution |
| `report-generator` | 1 | Single role execution |

### Quant Engine (stochastic-rs)
| Workflow | Steps | Description |
|----------|-------|-------------|
| `monte-carlo` | 1 | GBM / Heston / SABR / OU / CIR simulation |
| `option-pricing` | 1 | BSM / Heston / SABR pricing + Greeks |
| `risk-analysis` | 1 | VaR, CVaR, Drawdown, Sharpe, Tail Risk |
| `full-quant` | 4 | Risk → MC → Options → Composite Report |

### FinLLMOpt Models
| Workflow | Steps | Description |
|----------|-------|-------------|
| `finllm-chat` | 1 | Financial Q&A via FinChat-XS (360M) |
| `finllm-sentiment` | 1 | Sentiment via Llama-FinSent-S (~740M) |
| `finllm-analysis` | 3 | Chat + Sentiment + Combined |

### Research & Finance Ops
| Workflow | Steps | Description |
|----------|-------|-------------|
| `sentiment-research` | 4 | Evidence → Fundamentals → Technicals → Consolidate |
| `research-handoff` | 3 | Evidence → Interpretation → Gaps |
| `depreciation-run` | 4 | GL posting + Asset register (PHP) |
| `cost-allocation` | 3 | Allocation + GL posting (PHP) |
| `cash-reconciliation` | 3 | Bank reconciliation (PHP) |
| `research-to-allocation` | 5 | Research → Cost Allocation composite |
| `full-finance-close` | 6 | Depreciation + Allocation + Reconciliation |

---

## 8. Quantitative Models

### Stochastic Processes
```
GBM        X(t) = μ·X·dt + σ·X·dW
Heston     dS = μ·S·dt + √v·S·dW₁,  dv = κ(θ-v)dt + ξ·√v·dW₂
SABR       dF = α·Fᵝ·dW₁,  dα = ν·α·dW₂
OU         dX = θ(μ-X)dt + σ·dW
CIR        dr = κ(θ-r)dt + σ·√r·dW
```

### Option Pricing Greeks
```
BSM:         δ, γ, ν, θ, ρ, vanna, charm
Heston:      call / put price via Fourier inversion
SABR:        closed-form approximation
```

### Risk Metrics
```
VaR(α)      = inf{x: P(R ≤ x) ≥ α}
CVaR(α)     = E[R | R ≤ VaR(α)]
Sharpe      = (μ_R - r_f) / σ_R
Drawdown    = max(peak - trough) / peak
```

---

## 9. Key Differentiators

1. **Hybrid Architecture** — Python orchestrator with Rust quant engine and optional PHP finance bridge
2. **Saga Pattern** — Reliable multi-step execution with automatic reverse compensation on failure
3. **3 Execution Modes** — Full pipeline, single-role, or partial run for flexibility
4. **Quality Gates** — 4 checkpoints enforce data quality before proceeding
5. **Quant Engine** — 120+ stochastic processes via SIMD-optimized Rust, orders of magnitude faster than pure Python
6. **Tiny AI Models** — FinChat-XS (360M) and pruned Llama-FinSent-S (~740M) run locally on commodity hardware — no API costs
7. **Dual UI** — CLI for automation + Web dashboard (Next.js) + REST API for integration
8. **Enterprise Ready** — Tenant isolation, audit logs, structured JSON output, markdown reports

---

## 10. Quick Start

```bash
# Monte Carlo simulation
python3 -m src.orchestrator.cli monte-carlo \
  --data '{"model_type":"heston","spot":100,"mu":0.05,"n_paths":1000}'

# Full AI Finance Team with CSV
python3 -m src.orchestrator.cli ai-finance-team \
  --company "Acme Corp" \
  --raw-data data/samples/acme_sales_q1_2024.csv

# Web dashboard
python3 -m src.orchestrator.web.run

# Frontend
cd frontend && npm run dev
```

---

*Built with Python 3.9+, Rust (PyO3), Next.js 14, FastAPI, PyTorch 2.8, and HuggingFace Transformers.*
