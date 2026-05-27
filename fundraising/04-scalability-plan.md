# QuantWise — Scalability Plan

## Current Architecture Limits

| Dimension | Current Limit | What breaks beyond this |
|-----------|--------------|------------------------|
| Concurrent users | 5-8 | LLM rate limits, SQLite write contention |
| Tickers per run | 10-20 | Memory (1.2GB for 19 agents × 20 tickers) |
| Backtest duration | 5 years | Sequential day processing (45 min for 5yr) |
| Flows stored | Unlimited | SQLite handles 10K+ rows fine |
| API endpoints | 56 | No limit, well-structured |
| Agents | 19 | Graph complexity, LLM cost |

---

## Scaling Path: 3 Stages

### Stage 1: Development → Beta (0-100 users)
**Timeline**: Now — Current state serves this well

```
Architecture:
┌─────────┐     ┌──────────────┐     ┌───────────┐
│ Browser │────▶│ FastAPI      │────▶│ SQLite    │
│ (1-100) │     │ (1 process)  │     │ (single)  │
└─────────┘     └──────┬───────┘     └───────────┘
                       │
                ┌──────┴──────┐
                │ Rust Engine │
                └─────────────┘
```

**Changes needed**: None. Current setup handles this level.

---

### Stage 2: Growth (100-1,000 users)
**Timeline**: 1-2 months after funding

```
Architecture:
┌─────────┐     ┌─────────────────┐     ┌──────────────┐
│ Browser │────▶│ Load Balancer   │────▶│ FastAPI x4   │
│         │     │ (nginx/Caddy)   │     │ (uvicorn     │
└─────────┘     └────────┬────────┘     │  --workers 4)│
                         │              └──────┬───────┘
                         │                     │
                  ┌──────┴──────┐              │
                  │ CDN         │      ┌───────┴───────┐
                  │ (static     │      │ PostgreSQL    │
                  │  assets)    │      │ + Redis cache │
                  └─────────────┘      └───────────────┘
```

**Changes needed:**

| Change | Effort | Why |
|--------|--------|-----|
| SQLite → PostgreSQL | 2 days | Concurrent writes, better query performance |
| Add Redis cache | 1 day | Cache agent outputs (TTL 1h), price data (TTL 15min) |
| Uvicorn workers 4 | 5 min | 4x request throughput |
| nginx reverse proxy | 2 hours | Load balancing, SSL termination |
| Static assets CDN | 1 hour | Serve frontend from CDN, reduce backend load |
| Docker Compose | 4 hours | Reproducible deployment |

**Expected throughput**: 40-80 concurrent requests, 400+ daily active users

---

### Stage 3: Scale (1,000-10,000+ users)
**Timeline**: 3-6 months after funding

```
Architecture:
┌─────────┐     ┌──────────┐     ┌─────────────────┐     ┌──────────────┐
│ Browser │────▶│ CloudFront│───▶│ ALB / nginx     │────▶│ FastAPI pods  │
│         │     │ (CDN)    │     │ (auto-scaling)  │     │ (k8s, 4-16)  │
└─────────┘     └──────────┘     └─────────────────┘     └──────┬───────┘
                                                               │
                    ┌───────────────────────────────────────────┤
                    │                        │                  │
             ┌──────┴──────┐       ┌─────────┴─────────┐  ┌────┴────┐
             │ PostgreSQL  │       │ Redis Cluster     │  │ Celery  │
             │ (RDS/Aurora)│       │ (ElastiCache)     │  │ Workers │
             │ + Read      │       │ + Rate Limiting   │  │ (async  │
             │ Replicas    │       │ + Session Store   │  │ backtest)│
             └─────────────┘       └───────────────────┘  └─────────┘
```

**Changes needed:**

| Change | Effort | Why |
|--------|--------|-----|
| Kubernetes deployment | 2 weeks | Auto-scaling, rolling updates, self-healing |
| Celery worker pool | 1 week | Async backtest execution, decouple from API |
| Database read replicas | 2 days | Scale reads separate from writes |
| Redis cluster | 1 day | Distributed caching, rate limiting |
| Agent parallelization | 2 weeks | Run independent agents concurrently |
| Multi-region deployment | 1 month | Global latency optimization |
| Monitoring stack | 1 week | Prometheus + Grafana, alerting |

**Expected throughput**: 400-800 concurrent requests, 5,000+ daily active users

---

## Key Scaling Decisions

### 1. LLM Provider Strategy

As user count grows, LLM costs dominate. Three-tier strategy:

```python
agents = {
    "free_tier": {
        "provider": "groq",
        "model": "llama-3.1-8b",
        "agents": 3,          # Limited agent count
        "cost_per_run": $0.002
    },
    "pro_tier": {
        "provider": "groq",
        "model": "llama-3.3-70b",
        "agents": 10,
        "cost_per_run": $0.015
    },
    "enterprise_tier": {
        "provider": "openai",
        "model": "gpt-4o",
        "agents": 19,
        "cost_per_run": $0.08
    }
}
```

### 2. Agent Parallelization

Current: Sequential (19 agents × 1-4s = 19-76s)
Optimized: Parallel batches

```python
# Phase 1: Independent agents (all run in parallel)
independent_agents = [
    technical_analyst, fundamentals_analyst,
    sentiment_analyst, news_sentiment_analyst,
    valuation_analyst, growth_analyst
]

# Phase 2: Persona-based agents (parallel within groups)
value_agents = [buffett, graham, munger, pabrai]      # parallel
growth_agents = [wood, lynch, fisher]                  # parallel
macro_agents = [druckenmiller, soros, jhunjhunwala]    # parallel
event_agents = [ackman, burry, paulson, icahn]         # parallel

# Phase 3: Risk + Portfolio (sequential, depends on all signals)
risk_manager → portfolio_manager
```

**Expected improvement**: 19-76s → 8-15s (60-80% faster)

### 3. Backtest Optimization

Current: Sequential day-by-day (252 days = 252 sequential LLM calls)
Optimized: Weekly/monthly rebalance simulation

```python
# Option A: Monthly rebalance (12 calls/year instead of 252)
# 95% accuracy vs daily rebalance, 20x faster

# Option B: Weekly rebalance (52 calls/year instead of 252)
# 98% accuracy vs daily rebalance, 5x faster

# Option C: Event-driven (rebalance only on significant signals)
# Rebalance when consensus confidence > 70% and signal flips
# Typically 10-20 rebalances/year, 15-25x faster
```

### 4. Database Scaling

| Stage | Database | Connection Pool | Read Replicas | Sharding |
|-------|----------|----------------|---------------|----------|
| Beta | SQLite | N/A (single) | 0 | None (per-user file) |
| Growth | PostgreSQL 16 | 20 | 0 | None |
| Scale | Aurora PostgreSQL | 100 | 2-3 read replicas | By tenant_id |

### 5. Caching Strategy

| Data Type | Cache | TTL | Invalidation |
|-----------|-------|-----|-------------|
| Agent analysis output | Redis | 1 hour | TTL expiry |
| Price data | Redis | 15 min | TTL + webhook |
| Financial metrics | Redis | 24 hours | TTL expiry |
| User flows | PostgreSQL | — | Direct write |
| Frontend assets | CloudFront CDN | 1 year | Cache bust via hash |
| LLM responses | Redis | 1 hour | TTL expiry |

---

## Infrastructure Cost Projections

| Stage | Monthly Cost | Services |
|-------|-------------|----------|
| Beta (current) | $20-50/mo | Local dev + free tier LLM |
| Growth (100 users) | $500-1,000/mo | 2× $20 VPS + PostgreSQL ($15) + Redis ($15) |
| Scale (1,000 users) | $3,000-5,000/mo | k8s cluster ($500) + Aurora ($200) + Redis ($100) + LLM ($2,000) |
| Enterprise (10K+ users) | $15,000-25,000/mo | Multi-region + dedicated LLM + support |

---

## Key Metrics to Monitor

| Metric | Warning | Critical | Action |
|--------|---------|----------|--------|
| API p95 latency | >500ms | >2s | Scale API workers |
| LLM error rate | >1% | >5% | Failover provider |
| SQLite/Postgres connections | >50% pool | >80% pool | Add read replicas |
| Memory usage | >70% | >90% | Scale up/out |
| Backtest queue length | >10 | >50 | Add Celery workers |
| Concurrent users | >100 | >500 | Pre-warm + autoscale |
