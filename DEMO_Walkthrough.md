# DEMO Walkthrough — AI Finance Team

A step-by-step guide to running the hybrid workflow orchestrator, from CLI invocation to multi-role analysis and final deliverables.

---

## 1. Overview

The **AI Finance Team** is an automated financial analysis pipeline that simulates three collaborative roles:

| Role | Responsibility |
|------|---------------|
| **Revenue Analyst** | Parses raw data (CSV/JSON), computes totals, breaks down by product/region/customer/month, flags risks, generates recommendations |
| **Financial Controller** | Verifies calculations, reconciles product vs total revenue, performs variance analysis against budget, certifies or flags for review |
| **Report Generator** | Synthesizes all outputs into an executive summary, slide deck, structured report, and improvement recommendations |

The workflow engine uses a **Saga pattern** — if any step fails, all preceding steps are compensated (rolled back) in reverse order.

---

## 2. Prerequisites

- Python 3.9+
- Install the package: `pip install -e .`
- (Optional) PHP 8.1+ and `composer require azaharizaman/nexus-finance-operations` for finance operations workflows

### Quick check

```bash
python -m src.orchestrator.cli --list
```

Expected output:

```
┌───────────────────────┬──────────────────────────────────────────────────────────┐
│ Workflow              │ Description                                              │
├───────────────────────┼──────────────────────────────────────────────────────────┤
│ sentiment-research    │ Multi-agent sentiment research (evidence → fundamentals) │
│ research-handoff      │ Three-stage research handoff (evidence → interpretation) │
│ depreciation-run      │ Depreciation run with GL posting (requires Nexus PHP)    │
│ cost-allocation       │ Cost allocation with GL posting (requires Nexus PHP)     │
│ cash-reconciliation   │ Bank reconciliation with adjusting entries (Nexus PHP)   │
│ research-to-allocation│ Research → Cost allocation composite workflow            │
│ full-finance-close    │ Complete period close: depreciation + allocation + recon │
│ ai-finance-team       │ Full AI Finance Team: intake → analysis → control →      │
│                       │ report → delivery                                        │
└───────────────────────┴──────────────────────────────────────────────────────────┘
```

---

## 3. Running the AI Finance Team

### 3a. With CSV data (recommended)

The sample CSV contains 25 transactions over Q1 2024 for Acme Corp across 4 products, 4 regions, and 3 customer segments.

```bash
python -m src.orchestrator.cli ai-finance-team \
  --company "Acme Corp" \
  --raw-data data/samples/acme_sales_q1_2024.csv \
  --data '{"budgeted_revenue": 120000}'
```

### 3b. With JSON data

```bash
python -m src.orchestrator.cli ai-finance-team \
  --company "Acme Corp" \
  --raw-data data/samples/acme_revenue_q1_2026.json \
  --data '{"budgeted_revenue": 120000}'
```

### 3c. All flags

```
--company TEXT     Company name (injected into SharedContext for reports)
--raw-data PATH    CSV or JSON file with transaction data (auto-detected by extension)
--data JSON        Extra workflow data, e.g. '{"budgeted_revenue": 120000}'
--tenant TEXT      Tenant ID (default: "default")
--nexus-script PATH  Path to nexus-cli.php (for finance workflows)
--json             Output raw JSON instead of formatted display
```

---

## 4. Step-by-Step Walkthrough

### Step 1: Data Intake

The pipeline validates and logs the incoming data source. It detects CSV vs JSON, counts rows, and reports any missing metadata (product catalog, region mappings).

### Step 2: Revenue Analyst

The analyst processes all transactions and computes:

**Key Metrics (from sample CSV)**
```
Total Revenue:    $273,150
Transactions:     25
Average Ticket:   $10,926
```

**Product Breakdown**
| Product         | Revenue     | % of Total |
|-----------------|-------------|-----------|
| Widget_Pro      | $63,125     | 23.1%     |
| Gadget_Plus     | $98,100     | 35.9%     |
| Service_Package | $100,000    | 36.6%     |
| Legacy_Basic    | $10,675     | 3.9%      |

**Monthly Revenue**
| Month     | Revenue    | % of Quarter |
|-----------|-----------|-------------|
| 2024-01   | $66,225   | 24.2%       |
| 2024-02   | $65,500   | 24.0%       |
| 2024-03   | $141,425  | 51.8%       |

**Flags Raised**
- Region 'South' underperforming (13.4% of revenue)
- Region 'East' underperforming (13.3% of revenue)
- Product 'Legacy_Basic' represents only 3.9% of revenue — declining product

**Recommendations**
- Accelerate Gadget_Plus sales — highest contributor
- Investigate South region — only 13.4% of revenue
- Review Legacy_Basic strategy — declining product

### Step 3: Financial Controller

The controller cross-checks the Revenue Analyst's work:

- **Product revenue reconciles**: Sum of product revenue ($273,150) matches total ($273,150) ✓
- **Monthly revenue reconciles**: Sum of monthly revenue ($273,150) matches total ✓
- **Budget variance**: $273,150 actual vs $120,000 budgeted = **+127.6% favorable**
- **Flag**: Revenue variance +127.6% exceeds 10% threshold — escalate
- **Certification**: Requires review (critical variance flagged)

### Step 4: Report Generator

Produces three artifacts:

**Executive Summary** (Markdown)
```
## Executive Summary — Acme Corp
Period: Q1 2024

### Key Metrics
| Metric              | Value           |
|---------------------|-----------------|
| Total Revenue       | $273,150        |
| Transactions        | 25              |
| Average Ticket      | $10,926         |
| Verification        | verified        |
| Data Quality        | 100%            |
| vs Budget           | +127.6%         |
```

**Slide Deck** (structured data — 10 slides)
1. Title — "Acme Corp — Q1 2024 Financial Review"
2. Executive Dashboard — Revenue, Transactions, Avg Deal
3. Revenue Trend chart — monthly data
4. Budget Performance table — Actual vs Budget
5. Product Mix table — 4 products with shares
6. Regional Performance table — 4 regions
7. Customer Segmentation breakdown — Enterprise, SMB, Mid-Market
8. Key Insights (strengths)
9. Areas for Improvement
10. Recommended Actions

**Strengths**
- Beat revenue budget by 127.6%
- Data quality at 100% — clean data

**Improvements**
- South region at 13.4% — needs attention
- East region at 13.3% — needs attention

### Step 5: Delivery

Packages all outputs with a status summary:

```json
{
  "status": "complete",
  "deliverables": {
    "executive_summary": "...",
    "slides": [...],
    "full_report": "..."
  },
  "metrics": {
    "total_revenue": 273150,
    "verification": "verified"
  },
  "flags": ["Revenue variance +127.6% exceeds 10% threshold..."]
}
```

---

## 5. CLI Output

Running the command produces a console display:

```
╭─ Workflow Result ───────────────────────────────────╮
│ Workflow: AI-Finance-Team                           │
│ ID: ai-finance-team-20260523-xxxxxx                 │
│ State: completed                                    │
│ Steps: 5                                            │
╰─────────────────────────────────────────────────────╯
Step Execution
├── data-intake: Validate and log uploaded data sources — OK
├── revenue-analyst: Analyze revenue — OK
├── financial-controller: Verify revenue analysis — OK
├── report-generator: Generate executive summary — OK
└── delivery: Package all outputs with summary index — OK
```

Use `--json` for machine-readable output:

```bash
python -m src.orchestrator.cli ai-finance-team \
  --company "Acme Corp" \
  --raw-data data/samples/acme_sales_q1_2024.csv \
  --data '{"budgeted_revenue": 120000}' \
  --json
```

---

## 6. Other Workflows

### Sentiment Research

```bash
python -m src.orchestrator.cli sentiment-research --ticker AAPL
```

Runs 4 agent steps: evidence gathering → fundamentals analysis → technical analysis → consolidation.

### Full Finance Close (requires PHP nexus)

```bash
python -m src.orchestrator.cli full-finance-close \
  --tenant acme \
  --period 2026-05 \
  --nexus-script bin/nexus-cli.php
```

Runs 6 steps: verify period → depreciation → cost allocation → cash reconciliation → review → close.

---

## 7. Architecture Notes

- **Saga pattern**: Failed steps trigger reverse-order compensation. Each step can define its own `compensate()` logic.
- **Step types**: `AgentStep` (custom agent function with input mapper), `PythonStep` (generic function), `FinanceStep` (PHP bridge via NexusConnector), `CompositeStep` (nested sub-workflow).
- **Data flow**: Step results are stored in `context.step_results[step_id]` and `context.data["step_results"][step_id]`.
- **SharedContext**: A dataclass holding company config (fiscal year, currency, targets, formats) injected into every role.
- **CSV auto-detection**: When `--raw-data` ends in `.csv`, the CLI reads the raw text into `data["raw_csv"]`; the Revenue Analyst's `_parse_csv()` handles the rest.

---

## 8. Test Suite

```bash
python -m pytest tests/orchestrator/ -v --tb=short
```

Coverage: 213 tests across 11 files covering all core engine classes, roles, workflows, connectors, and CLI.

---

## 9. Troubleshooting

| Symptom | Fix |
|---------|-----|
| `ModuleNotFoundError: No module named 'src'` | Run `pip install -e .` from project root |
| `php: command not found` in finance workflows | Install PHP and `composer require azaharizaman/nexus-finance-operations` |
| CSV not parsing | Ensure CSV has columns: `date,product,region,quantity,unit_price,customer_type` |
| Budget variance not showing | Pass `--data '{"budgeted_revenue": 120000}'` |
| Company name not appearing | Include `--company "Acme Corp"` flag |
