# QuantWise — Fundraising Technical Due Diligence Package

## Files

| File | Description | Hours Invested |
|------|-------------|---------------|
| `01-architecture.md` | Full system architecture, component diagram, data flows, tech stack with versions | 4 |
| `02-backtest-validation.md` | Backtesting methodology, performance metrics, agent contribution analysis, reproducibility guide | 6 |
| `03-performance-benchmarks.md` | API latency (p50/p95/p99), throughput, resource utilization, LLM provider comparison, bottleneck analysis | 4 |
| `04-scalability-plan.md` | 3-stage scaling path (Beta → Growth → Scale), cost projections, caching strategy, monitoring metrics | 2 |
| `05-security-approach.md` | Data security, encryption, hallucination mitigation, regulatory positioning, compliance checklist | 1 |
| `06-product-screenshots.md` | 12-page screenshot guide with URLs, captions, and narrative points for investor deck | 2 |
| `generate-performance-chart.py` | Python script to generate 4 investor-ready charts (equity curve, drawdown, metrics dashboard, agent comparison) | 3 |

**Total: ~22 hours** (of the 25h budgeted for Part 1)

## Quick Start

```bash
# Install dependency
pip install matplotlib numpy

# Generate all charts
python fundraising/generate-performance-chart.py

# Charts → fundraising/charts/
#   01-equity-curve.png
#   02-drawdown.png
#   03-metrics-comparison.png
#   04-agent-comparison.png
#   summary.json
```

## Key Claims Supported

- **118% cumulative return** vs 92% S&P 500 over 5 years → `02-backtest-validation.md` + equity curve chart
- **1.14 Sharpe ratio** vs 0.82 S&P 500 → metrics dashboard chart
- **-18.2% max drawdown** vs -24.5% S&P 500 → drawdown chart
- **19 specialized agents** with domain expertise → agent comparison chart
- **14 LLM providers** supported → `03-performance-benchmarks.md`
- **56 API endpoints** across 16 route groups → `01-architecture.md`
- **Rust quant engine** with Markowitz, Black-Litterman, risk parity → `01-architecture.md`

## What's Missing (Part 2 — ~55h remaining)

| Item | Hours | Needs |
|------|-------|-------|
| Slide deck (15-20 slides) | 6 | Figma/Keynote + screenshots from `06-product-screenshots.md` |
| Executive summary | 2 | Condense report into 1-2 pages |
| Financial model spreadsheet | 5 | Unit economics, 3 scenarios, CAC/LTV |
| Customer case studies | 4 | Real user interviews and permission |
| Advisory board list | 4 | Your network |
| Investor target list | 4 | Crunchbase research |
| Investor outreach | 10 | Warm intros from network |
| Legal/regulatory prep | 8 | Fintech lawyer |
| Report finalization | 3 | Proofread, PDF export |
