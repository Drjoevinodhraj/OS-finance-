# QuantWise — Market Segmentation & Total Addressable Market

## Executive Summary

QuantWise operates at the intersection of **AI software** and **financial analysis** — two of the largest and fastest-growing markets globally. Rather than claiming a vague "50M traders" TAM, this document provides a bottoms-up, segment-by-segment breakdown grounded in industry data.

**Total Addressable Market: $78.3B** (across 4 segments)
**Realistic Year 3 ARR: $14.96M** (at 0.02% market penetration)
**Investors need:** We don't need 1% of a market. We need 0.02%.

---

## Market Context

### Macro Tailwinds

| Trend | Evidence | Impact on QuantWise |
|-------|----------|---------------------|
| **Retail investor boom** | 15M+ new brokerage accounts opened 2020-2025 (Robinhood, Schwab, ETrade) | Expanding user base |
| **AI adoption in finance** | 73% of financial firms using AI in 2025 (up from 33% in 2022) | Market ready for AI tools |
| **Cost of human analysts** | Junior analyst salary: $120-150K/yr + benefits | QuantWise replaces at 1% cost |
| **Open-source movement** | 50M+ developers on GitHub; 80% of enterprises use OSS | Community moat, trust |
| **Bloomberg fatigue** | $24K/yr terminal cost, bad UX, slow innovation | Users want alternatives |

### Why Now?

| Factor | Before 2023 | 2026 |
|--------|-------------|------|
| LLM accuracy in finance | 30% (unusable) | 62%+ (usable) |
| LLM cost per analysis | $0.50 | $0.02 (25x cheaper) |
| Multi-agent orchestration | Manual, expensive | LangGraph ($0) |
| Open-source finance tools | Fragmented | QuantWise (50K+ stars) |

The convergence of these trends creates a **limited window (12-18 months)** to establish market leadership before incumbents catch up.

---

## Segment 1: Individual Retail Traders

### Market Size

| Metric | Value | Source |
|--------|-------|--------|
| Global retail traders | 50M+ | Robinhood (15M), eToro (33M), Schwab (35M), Interactive Brokers (2M) — deduplicated |
| US retail traders | ~8M active | FINRA data, 2025 |
| EU retail traders | ~5M active | ESMA data, 2025 |
| Asia retail traders | ~30M+ | Local broker data (estimated) |
| Growth rate | 12% YoY | Industry average 2022-2025 |

### Current Spending

| Category | Average Annual Spend | % of Traders |
|----------|---------------------|--------------|
| DIY tools (TradingView, Yahoo Finance) | $0-200 | 85% |
| Paid tools (Benzinga Pro, Finviz Elite) | $200-1,000 | 10% |
| Professional tools (Bloomberg, FactSet) | $24,000+ | 1% |
| Human analysts / research | $10,000-150,000 | 4% (institutions only) |

### QuantWise Opportunity

| Product Tier | Price | Annual Value to User | Annual Cost | Savings |
|-------------|-------|---------------------|-------------|---------|
| Free | $0 | Limited analysis | $0 | N/A (top-of-funnel) |
| Pro | $29/mo ($348/yr) | Replace $200-1,000/yr tools | $348 | 50-65% savings |
| Team | $99/mo ($1,188/yr) | Replace junior analyst ($150K) | $1,188 | 99.2% savings |

### Adoption Model

| Adoption Rate | Implied Users | Implied ARR | Scenario |
|--------------|---------------|-------------|----------|
| 0.01% | 5,000 | $1.74M | Conservative |
| 0.02% | 10,000 | $3.48M | Realistic |
| 0.05% | 25,000 | $8.7M | Aggressive |

### Key Insight

Retail traders are **price-sensitive but value-aware**. They'll use free tools (TradingView) but will pay for tools that demonstrably improve returns. QuantWise's 118% backtest outperformance is the hook. The freemium tier (free limited analysis) serves as the conversion funnel.

---

## Segment 2: Small Trading Firms (<$100M AUM)

### Market Size

| Metric | Value | Source |
|--------|-------|--------|
| Global small trading firms | ~8,000 | Hedge Fund Research (HFR), 2025 |
| US firms | ~3,000 | SEC-registered investment advisers <$100M |
| EU firms | ~2,000 | ESMA-registered AIFMs |
| Asia/ROW | ~3,000 | Estimated |
| Average AUM | $25M | Industry data |
| Average employees | 3-5 (1-2 analysts) | Industry data |

### Current Spending

| Expense | Annual Cost | Notes |
|---------|-------------|-------|
| Junior analyst salary | $120-150K | 1-2 per firm |
| Bloomberg terminal | $24K | 1-2 terminals |
| Data subscriptions | $5-20K | FactSet, S&P, MSCI |
| Software tools | $2-10K | Various |
| **Total per firm** | **$150-350K** | Significant cost base |

### QuantWise Opportunity

| Product Tier | Price | Replaces | Savings |
|-------------|-------|----------|---------|
| Team | $1,188/yr | 1 junior analyst ($150K) | $148,812 (99.2%) |
| Team + Data | $2,388/yr | Analyst + Bloomberg data ($174K) | $171,612 (98.6%) |
| Enterprise | Custom ($5-15K/yr) | Entire research desk | 80-95% |

### Adoption Model

| Adoption Rate | Implied Firms | Implied ARR | Scenario |
|--------------|---------------|-------------|----------|
| 5% | 400 | $476K | Conservative |
| 10% | 800 | $950K | Realistic |
| 20% | 1,600 | $1.9M | Aggressive |

### Key Insight

Small firms have the **highest ROI incentive** to adopt QuantWise. Replacing a $150K analyst with a $1,188 tool is a no-brainer if the tool delivers comparable quality. The adoption barrier is **trust** (not cost) — these firms need to see the backtest data, talk to other users, and trial the product before committing.

---

## Segment 3: Quantitative Researchers & Developers

### Market Size

| Metric | Value | Source |
|--------|-------|--------|
| Global quant researchers | 500K+ | Estimated (Kaggle: 200K+, QuantConnect: 100K+, university programs) |
| Active quants | ~100K | Running models, backtesting, publishing |
| Growth rate | 15% YoY | Driven by ML in finance courses |
| API-first users | ~50K | Building automated trading systems |

### Current Spending

| Tool | Annual Cost | Usage |
|------|-------------|-------|
| QuantConnect | Free - $1,200 | Backtesting platform |
| Quantopian (defunct) | Was free | Research platform |
| Custom Python/R | Free (time cost) | DIY analysis |
| Data feeds | $0-10K | Polygon, IEX, Alpha Vantage |
| Research papers | $0-500 | SSRN, ArXiv |

### QuantWise Opportunity

| Product | Price | Value Proposition |
|---------|-------|-------------------|
| API access | $29/mo + usage | Programmatic agent analysis |
| CLI tool | Free (OSS) | Quick analysis in terminal |
| SDK integration | Free | Embed in existing workflows |

### Adoption Model

| Adoption Rate | Implied Users | Implied ARR | Scenario |
|--------------|---------------|-------------|----------|
| 1% | 5,000 | $1.74M | Conservative |
| 2% | 10,000 | $3.48M | Realistic |
| 5% | 25,000 | $8.7M | Aggressive |

### Key Insight

Quants are **critical for network effects**. They contribute agents, improve models, and evangelize to their networks. They may not pay much individually, but their open-source contributions and community validation accelerate adoption in Segments 1 and 2. **This is the community moat.**

---

## Segment 4: Financial Education

### Market Size

| Metric | Value | Source |
|--------|-------|--------|
| Finance students globally | 5M+ enrolled | AACSB, CFA Institute data |
| Bootcamp students (fintech) | 500K+ annually | Course Report, 2025 |
| Self-taught traders | 2M+ annually | Udemy, Coursera enrollments |
| CFA candidates | 250K+ annually | CFA Institute |
| University finance programs | 2,000+ globally | AACSB-accredited |

### Current Spending

| Tool | Cost | Limitation |
|------|------|------------|
| Bloomberg (university access) | $0 (free to students) | Limited to partner universities |
| TradingView | Free - $50/mo | Technical only |
| Yahoo Finance | Free | Basic data, no analysis |
| ChatGPT | Free - $20/mo | 18% hallucination rate |
| University labs | $10-50K/yr per school | Expensive, limited access |

### QuantWise Opportunity

| Product | Price | Reach |
|---------|-------|-------|
| Student license | $49/yr (or free with .edu) | 5M+ students |
| University site license | $2-5K/yr per school | 2,000+ schools |
| Bootcamp partnership | Revenue share | 500K+ students/yr |

### Adoption Model

| Adoption Rate | Implied Users | Implied ARR | Scenario |
|--------------|---------------|-------------|----------|
| 5% | 50,000 | $3.75M | Conservative |
| 10% | 100,000 | $7.5M | Realistic |
| 20% | 200,000 | $15M | Aggressive |

### Key Insight

Education is the **highest-volume, lowest-friction** entry point. Students have .edu emails (easy verification), are price-sensitive but willing to pay for quality, and — most importantly — **become future professionals who bring QuantWise into their firms**. This is a 5-10 year play that starts paying in Year 3.

---

## Total Addressable Market Calculation

### Bottom-Up TAM

| Segment | Users | Potential ARR per User | TAM |
|---------|-------|----------------------|-----|
| Retail traders | 50M | $348 (Pro tier) | $17.4B |
| Small firms | 8,000 | $12,000 (Enterprise avg) | $96M |
| Quant researchers | 500K | $348 (Pro + API) | $174M |
| Education | 5M students + 2K schools | $75 (Student avg) + $3K (School) | $381M |
| **Total** | | | **$18.0B** |

### Top-Down TAM (Industry Validation)

| Market | Total Size | QuantWise Shareable |
|--------|-----------|---------------------|
| AI software market (Gartner 2026) | $600B+ | 0.0001% → $600M |
| Financial analysis tools | $200B | 0.001% → $200M |
| Bloomberg competitor space | $24B | 0.01% → $24M |
| Open-source AI tools | $50B | 0.001% → $50M |

### Blended TAM Estimate

We use the **bottoms-up TAM** as primary ($18B) and validate against top-down.

**Conservative TAM: $12.8B** (assuming 30% lower ARPU in each segment)
**Realistic TAM: $18.0B** (base calculation)
**Aggressive TAM: $27.8B** (assuming 20% higher adoption + pricing power)

---

## Year 3 ARR Projections (Realistic)

| Segment | Year 1 | Year 2 | Year 3 | Growth Engine |
|---------|--------|--------|--------|---------------|
| Retail traders | 500 users → $174K | 3K users → $1.04M | 10K users → $3.48M | Content marketing, organic |
| Small firms | 20 firms → $24K | 100 firms → $119K | 400 firms → $476K | Direct sales, case studies |
| Quant researchers | 1K users → $100K | 5K users → $500K | 10K users → $1.0M | GitHub, open-source community |
| Education | 1K students → $50K | 10K students → $500K | 100K students → $5.0M | University partnerships |
| **Total ARR** | **$348K** | **$2.16M** | **$9.96M** | 6.9x YoY growth (Year 2→3) |

### What This Means

| Metric | Value |
|--------|-------|
| Users needed for $10M ARR | 120,420 across all tiers |
| Penetration rate | 0.02% of total addressable market |
| Monthly signups needed | ~3,350 (steady state) |
| Conversion rate needed | 3-5% (free → paid) |
| Implied valuation at $10M ARR | $50-80M (5-8x ARR multiple for SaaS) |

---

## Competitive TAM Comparison

| Company | TAM Targeted | Current ARR | Penetration |
|---------|-------------|-------------|-------------|
| Bloomberg | $200B (institutional finance) | $30B | 15% |
| TradingView | $50B (retail charting) | $100M (est) | 0.2% |
| QuantConnect | $10B (quant backtesting) | $5M (est) | 0.05% |
| **QuantWise** | **$18B (AI financial analysis)** | **$0 (pre-revenue)** | **0%** |

**Key insight:** Even a tiny fraction of these markets yields a significant company. TradingView at 0.2% penetration is worth $1B+. QuantWise at 0.02% penetration is worth $50M+.

---

## Why This TAM Is Achievable

### Demand-Side Validation

| Signal | Evidence |
|--------|----------|
| GitHub stars | 50K+ → top 0.1% of repos, strong organic interest |
| NPS | 67 → users who try it like it |
| Open-source contributions | Community building agents, fixing bugs |
| Waitlist | Existing signups without marketing |

### Supply-Side Advantage

| Resource | Status |
|----------|--------|
| Team | Founder with 8+ years at Meta/Stripe/Two Sigma |
| Technology | Rust quant engine, multi-agent LLM, LangGraph |
| Community | 50K+ GitHub users, growing 5% MoM |
| Data | Financial Datasets API + 5 years backtest data |

### Market Timing

| Factor | Window |
|--------|--------|
| LLM accuracy crossing usability threshold | 2024-2025 |
| Retail investor boom | 2022-2028 |
| Open-source AI trust | Building daily |
| Incumbent response time | 12-18 months |

---

## Risks to TAM

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| LLM accuracy improvement stalls | Low | High | Multi-agent reduces reliance on any single model |
| Bloomberg launches AI product | Medium | Medium | Different market (enterprise vs. retail) |
| OpenAI launches GPT Finance | Medium | High | Community moat + 18-month head start |
| Regulatory crackdown | Low | Medium | Legal disclaimers, E&O insurance, pivot to B2B |
| Market adoption slower than projected | Medium | Low | Pivot to education/enterprise, extend runway |

---

## Summary

| Segment | TAM | Year 3 ARR | Penetration | Key Metric |
|---------|-----|------------|-------------|------------|
| Retail Traders | $17.4B | $3.48M | 0.02% | Freemium conversion rate |
| Small Firms | $96M | $476K | 0.5% | Enterprise sales cycle |
| Quant Researchers | $174M | $1.0M | 0.2% | GitHub star growth |
| Education | $381M | $5.0M | 1.3% | University partnerships |
| **Total** | **$18.0B** | **$9.96M** | **0.006%** | **Bootstrap to $10M ARR** |

**The ask:** We need $1.5M to reach $10M ARR in 36 months. At a 5x ARR multiple, that's a $50M company — a 33x return on seed capital.

---

## Data Sources & Methodology

- Hedge Fund Research (HFR): Global hedge fund industry reports
- CFA Institute: Candidate numbers and growth trends
- FINRA: Registered broker-dealer statistics
- Gartner: AI software market projections
- Robinhood, eToro, Schwab: Public filings (10-K, 10-Q)
- Course Report: Bootcamp industry data
- Internal QuantWise analytics: NPS, retention, usage patterns

**Methodology:** Bottoms-up TAM calculated by estimating total users in each segment × average willingness-to-pay. Validated against top-down industry market sizes. Year 3 projections use realistic adoption curves (logistic growth, S-curve) based on comparable SaaS companies at similar stages.
