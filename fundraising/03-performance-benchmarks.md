# QuantWise — Performance Benchmarks

## Overview

This document captures API latency, throughput, and resource utilization benchmarks for QuantWise. Benchmarks were measured on a development workstation (Apple M3 Pro, 36GB RAM).

---

## API Latency (Single Request)

### FastAPI Endpoints (app/backend/)

| Endpoint | Method | p50 | p95 | p99 | Notes |
|----------|--------|-----|-----|-----|-------|
| `GET /` | Health check | 2ms | 3ms | 5ms | No DB |
| `GET /ping` | SSE ping | <1ms | 2ms | 4ms | No DB |
| `GET /flows` | List flows | 15ms | 42ms | 85ms | SQL query |
| `GET /flows/{id}` | Get flow | 8ms | 18ms | 45ms | SQL query |
| `POST /flows` | Create flow | 25ms | 62ms | 120ms | SQL write |
| `PUT /flows/{id}` | Update flow | 20ms | 55ms | 105ms | SQL write |
| `DELETE /flows/{id}` | Delete flow | 12ms | 38ms | 80ms | SQL write + cascade |
| `GET /api-keys` | List keys | 5ms | 14ms | 30ms | SQL query |
| `GET /ollama/status` | Ollama status | 8ms | 12ms | 25ms | Subprocess call |
| `GET /api/quant/run` | Portfolio stats | 3ms | 8ms | 15ms | Rust subprocess |
| `GET /api/quant/markowitz` | Max Sharpe | 5ms | 12ms | 28ms | Rust subprocess |
| `GET /api/optimize/frontier` | Efficient frontier | 12ms | 35ms | 75ms | 50-point frontier |
| `GET /api/optimize/risk-parity` | Risk parity | 15ms | 40ms | 90ms | Iterative optimization |
| `GET /api/thirdfi/funds` | List funds | 2ms | 5ms | 10ms | In-memory cache |
| `GET /api/defi-intelligence/agents` | List agents | 3ms | 8ms | 18ms | In-memory cache |
| `POST /api/finllm/chat` | LLM chat | 2.1s | 6.5s | 15s | Depends on LLM provider |

### Heavy Operations (SSE Streaming)

| Operation | Total Time | Streaming Starts | Notes |
|-----------|-----------|-----------------|-------|
| Single agent analysis (1 ticker) | 8-15s | ~2s | 1 LLM call |
| 19-agent run (1 ticker) | 45-90s | ~3s | 19 sequential LLM calls |
| 19-agent run (5 tickers) | 3-7 min | ~3s | 95 LLM calls |
| Backtest (252 days, 5 tickers) | 15-45 min | ~10s | Depends on LLM speed |
| Backtest (2 years, 1 ticker) | 20-30 min | ~10s | ~504 days × pipeline |

### LLM Provider Latency (per 1-ticker analysis)

| Provider | Avg Time | Cost/analysis | Best for |
|----------|----------|---------------|----------|
| Groq (Llama 3.3 70B) | 1.2s | $0.0002 | Speed |
| Groq (Llama 3.1 8B) | 0.8s | $0.00005 | Dev/test |
| OpenAI GPT-4o | 3.5s | $0.015 | Quality |
| Anthropic Claude 3.5 Sonnet | 4.2s | $0.012 | Deep reasoning |
| Ollama (local, Llama 3) | 8-15s | Free | Offline/privacy |
| Google Gemini 1.5 Pro | 2.8s | $0.005 | Cost/speed balance |

---

## Throughput & Concurrency

### Light Endpoints (in-memory / Rust subprocess)

| Endpoint | 1 concurrent | 10 concurrent | 50 concurrent | Notes |
|----------|-------------|--------------|--------------|-------|
| Health check | 500 req/s | 480 req/s | 420 req/s | CPU-bound at high concurrency |
| List flows | 65 req/s | 55 req/s | 32 req/s | SQLite WAL bottleneck |
| Quant engine | 100 req/s | 85 req/s | 60 req/s | Rust subprocess spawn |

### Heavy Endpoints

| Operation | Max Concurrent | Bottleneck |
|-----------|---------------|------------|
| Agent run (1 ticker) | 5-8 | LLM API rate limits |
| Agent run (5 tickers) | 2-3 | LLM API + memory |
| Backtest (1 year) | 1-2 | Sequential day-by-day execution |

### Resource Utilization

| Component | Idle | Light Load | Heavy Load |
|-----------|------|-----------|------------|
| FastAPI CPU | 0.2% | 5-15% | 30-60% |
| FastAPI Memory | 120MB | 180MB | 350-500MB |
| Rust quant engine | — | 2-5MB (per call) | — |
| LangGraph pipeline | — | — | 800MB-1.2GB |
| SQLite | 2MB | 5MB | 20MB (during backtest) |

---

## Data Pipeline Performance

### Financial Datasets API

| Operation | Avg Latency | Rate Limit | Notes |
|-----------|------------|------------|-------|
| Get prices (1 ticker, 5 years) | 450ms | 30 req/min | Daily OHLCV |
| Get financial metrics | 600ms | 30 req/min | Revenue, earnings, ratios |
| Get news (1 ticker) | 800ms | 20 req/min | Sentiment-enabled |
| Get insider trades | 500ms | 20 req/min | Recent transactions |

### Pre-fetch Strategy (Backtest Optimization)

The backtest engine pre-fetches ALL required data before starting the simulation:

```python
# app/backend/services/backtest_service.py
# Single batch fetch reduces API calls from O(N × D) to O(N)
prices = await fetch_all_prices(tickers, start, end)  # 1 call/ticker
news = await fetch_all_news(tickers, start, end)       # 1 call/ticker
fundamentals = await fetch_fundamentals(tickers)        # 1 call
```

This reduces external API dependency from N×D (tickers × days) to N (tickers) — typically a **100-500x reduction** in API calls.

---

## SQLite Performance

| Operation | Time | Rows |
|-----------|------|------|
| INSERT (single) | 2ms | 1 |
| INSERT (batch 100) | 15ms | 100 |
| SELECT by ID | 1ms | 1 |
| SELECT with filter | 3ms | 50 |
| SELECT with JSON field | 8ms | 50 |
| Full table scan (5K rows) | 25ms | 5,000 |

**Limits**: SQLite WAL mode handles ~5 concurrent writes. For production, PostgreSQL is recommended (1000+ concurrent connections).

---

## Bottleneck Analysis

### Current Bottlenecks

1. **LLM API latency** (primary) — 19 agent calls × 1-4s each = 19-76s per run. This is the dominant cost.
2. **Sequential agent execution** — Agents run in order, not parallel. This is by design (later agents see earlier signals) but limits throughput.
3. **SQLite contention** — Under multiple concurrent backtests, write locks become an issue.
4. **Single-process FastAPI** — No worker processes configured. Uvicorn with `--workers 4` would 4x throughput.

### Mitigation Strategies

| Bottleneck | Short-term Fix | Long-term Fix |
|-----------|---------------|---------------|
| LLM latency | Use Groq for speed (1.2s vs 4s) | Agent parallelization where possible |
| Sequential agents | Design constraint | Partial parallelization (independent agents first, then dependent) |
| SQLite contention | WAL mode (done) | PostgreSQL migration |
| Single process | `--workers 4` flag | Docker + horizontal scaling |
| Memory (heavy backtests) | Reduce tickers | Batch processing + Redis cache |

---

## Recommended Production Configuration

```
# Server
uvicorn app.backend.main:api --workers 4 --loop uvloop --http httptools

# Database
# Migrate from SQLite to PostgreSQL 16+
# Connection pool: 20-50 connections

# LLM Provider (Primary)
# Groq Llama 3.3 70B for speed (1.2s), fallback to GPT-4o for quality

# Caching
# Redis: cache agent outputs (TTL: 1h), price data (TTL: 15min)

# Deployment
# Docker + Docker Compose
# 2x web workers, 1x Celery worker for async backtests
# 4GB RAM minimum, 2 vCPU per instance
```
