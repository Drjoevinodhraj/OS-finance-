# QuantWise

This is a proof of concept for QuantWise, an AI-powered trading platform.  The goal of this project is to explore the use of AI to make trading decisions.  This project is for **educational** purposes only and is not intended for real trading or investment.

This system employs several agents working together:

1. Aswath Damodaran Agent - The Dean of Valuation, focuses on story, numbers, and disciplined valuation
2. Ben Graham Agent - The godfather of value investing, only buys hidden gems with a margin of safety
3. Bill Ackman Agent - An activist investor, takes bold positions and pushes for change
4. Cathie Wood Agent - The queen of growth investing, believes in the power of innovation and disruption
5. Charlie Munger Agent - Warren Buffett's partner, only buys wonderful businesses at fair prices
6. Michael Burry Agent - The Big Short contrarian who hunts for deep value
7. Mohnish Pabrai Agent - The Dhandho investor, who looks for doubles at low risk
8. Nassim Taleb Agent - The Black Swan risk analyst, focuses on tail risk, antifragility, and asymmetric payoffs
9. Peter Lynch Agent - Practical investor who seeks "ten-baggers" in everyday businesses
10. Phil Fisher Agent - Meticulous growth investor who uses deep "scuttlebutt" research 
11. Rakesh Jhunjhunwala Agent - The Big Bull of India
12. Stanley Druckenmiller Agent - Macro legend who hunts for asymmetric opportunities with growth potential
13. Warren Buffett Agent - The oracle of Omaha, seeks wonderful companies at a fair price
14. Valuation Agent - Calculates the intrinsic value of a stock and generates trading signals
15. Sentiment Agent - Analyzes market sentiment and generates trading signals
16. Fundamentals Agent - Analyzes fundamental data and generates trading signals
17. Technicals Agent - Analyzes technical indicators and generates trading signals
18. Risk Manager - Calculates risk metrics and sets position limits
19. Portfolio Manager - Makes final trading decisions and generates orders

<img width="1042" alt="Screenshot 2025-03-22 at 6 19 07 PM" src="https://github.com/user-attachments/assets/cbae3dcf-b571-490d-b0ad-3f0f035ac0d4" />

Note: the system does not actually make any trades.

[![Twitter Follow](https://img.shields.io/twitter/follow/virattt?style=social)](https://twitter.com/virattt)

## Disclaimer

This project is for **educational and research purposes only**.

- Not intended for real trading or investment
- No investment advice or guarantees provided
- Creator assumes no liability for financial losses
- Consult a financial advisor for investment decisions
- Past performance does not indicate future results

By using this software, you agree to use it solely for learning purposes.

## Table of Contents
- [How to Install](#how-to-install)
- [How to Run](#how-to-run)
  - [⌨️ Command Line Interface](#️-command-line-interface)
  - [🖥️ Web Application](#️-web-application)
- [AI Finance Team](#ai-finance-team)
  - [Overview](#overview)
  - [Prerequisites](#prerequisites-1)
  - [Running the AI Finance Team](#running-the-ai-finance-team)
  - [Step-by-Step Walkthrough](#step-by-step-walkthrough)
  - [CLI Output](#cli-output)
  - [Other Workflows](#other-workflows)
  - [Architecture Notes](#architecture-notes)
  - [Test Suite](#test-suite)
  - [Troubleshooting](#troubleshooting)
- [How to Contribute](#how-to-contribute)
- [Feature Requests](#feature-requests)
- [License](#license)

## How to Install

Before you can run the QuantWise, you'll need to install it and set up your API keys. These steps are common to both the full-stack web application and command line interface.

### 1. Clone the Repository

```bash
git clone https://github.com/virattt/quantwise.git
cd quantwise
```

### 2. Set up API keys

Create a `.env` file for your API keys:
```bash
# Create .env file for your API keys (in the root directory)
cp .env.example .env
```

Open and edit the `.env` file to add your API keys:
```bash
# For running LLMs hosted by openai (gpt-4o, gpt-4o-mini, etc.)
OPENAI_API_KEY=your-openai-api-key

# For getting financial data to power the QuantWise
FINANCIAL_DATASETS_API_KEY=your-financial-datasets-api-key
```

**Important**: You must set at least one LLM API key (e.g. `OPENAI_API_KEY`, `GROQ_API_KEY`, `ANTHROPIC_API_KEY`, or `DEEPSEEK_API_KEY`) for the QuantWise to work. 

## How to Run

### ⌨️ Command Line Interface

You can run the QuantWise directly via terminal. This approach offers more granular control and is useful for automation, scripting, and integration purposes.

<img width="992" alt="Screenshot 2025-01-06 at 5 50 17 PM" src="https://github.com/user-attachments/assets/e8ca04bf-9989-4a7d-a8b4-34e04666663b" />

#### Quick Start

1. Install Poetry (if not already installed):
```bash
curl -sSL https://install.python-poetry.org | python3 -
```

2. Install dependencies:
```bash
poetry install
```

#### Run the QuantWise
```bash
poetry run python src/main.py --ticker AAPL,MSFT,NVDA
```

You can also specify a `--ollama` flag to run the AI QuantWise using local LLMs.

```bash
poetry run python src/main.py --ticker AAPL,MSFT,NVDA --ollama
```

You can optionally specify the start and end dates to make decisions over a specific time period.

```bash
poetry run python src/main.py --ticker AAPL,MSFT,NVDA --start-date 2024-01-01 --end-date 2024-03-01
```

#### Run the Backtester
```bash
poetry run python src/backtester.py --ticker AAPL,MSFT,NVDA
```

**Example Output:**
<img width="941" alt="Screenshot 2025-01-06 at 5 47 52 PM" src="https://github.com/user-attachments/assets/00e794ea-8628-44e6-9a84-8f8a31ad3b47" />


Note: The `--ollama`, `--start-date`, and `--end-date` flags work for the backtester, as well!

### 🖥️ Web Application

The new way to run the QuantWise is through our web application that provides a user-friendly interface. This is recommended for users who prefer visual interfaces over command line tools.

Please see detailed instructions on how to install and run the web application [here](https://github.com/virattt/quantwise/tree/main/app).

<img width="1721" alt="Screenshot 2025-06-28 at 6 41 03 PM" src="https://github.com/user-attachments/assets/b95ab696-c9f4-416c-9ad1-51feb1f5374b" />


## AI Finance Team

An automated financial analysis pipeline that simulates three collaborative roles:

| Role | Responsibility |
|------|---------------|
| **Revenue Analyst** | Parses raw data (CSV/JSON), computes totals, breaks down by product/region/customer/month, flags risks, generates recommendations |
| **Financial Controller** | Verifies calculations, reconciles product vs total revenue, performs variance analysis against budget, certifies or flags for review |
| **Report Generator** | Synthesizes all outputs into an executive summary, slide deck, structured report, and improvement recommendations |

The workflow engine uses a **Saga pattern** — if any step fails, all preceding steps are compensated (rolled back) in reverse order.

### Prerequisites

- Python 3.9+
- Install the package: `pip install -e .`
- (Optional) PHP 8.1+ and `composer require azaharizaman/nexus-finance-operations` for finance operations workflows

#### Quick check

```bash
python -m src.orchestrator.cli --list
```

### Running the AI Finance Team

#### With CSV data (recommended)

```bash
python -m src.orchestrator.cli ai-finance-team \
  --company "Acme Corp" \
  --raw-data data/samples/acme_sales_q1_2024.csv \
  --data '{"budgeted_revenue": 120000}'
```

#### With JSON data

```bash
python -m src.orchestrator.cli ai-finance-team \
  --company "Acme Corp" \
  --raw-data data/samples/acme_revenue_q1_2026.json \
  --data '{"budgeted_revenue": 120000}'
```

#### All flags

```
--company TEXT     Company name (injected into SharedContext for reports)
--raw-data PATH    CSV or JSON file with transaction data (auto-detected by extension)
--data JSON        Extra workflow data, e.g. '{"budgeted_revenue": 120000}'
--tenant TEXT      Tenant ID (default: "default")
--nexus-script PATH  Path to nexus-cli.php (for finance workflows)
--json             Output raw JSON instead of formatted display
```

### Step-by-Step Walkthrough

#### Step 1: Data Intake

Validates and logs the incoming data source. Detects CSV vs JSON, counts rows, and reports missing metadata.

#### Step 2: Revenue Analyst

Processes all transactions and computes key metrics:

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

#### Step 3: Financial Controller

Cross-checks the Revenue Analyst's work:

- **Product revenue reconciles**: Sum of product revenue matches total ✓
- **Monthly revenue reconciles**: Sum of monthly revenue matches total ✓
- **Budget variance**: $273,150 actual vs $120,000 budgeted = **+127.6% favorable**
- **Flag**: Revenue variance +127.6% exceeds 10% threshold — escalate
- **Certification**: Requires review (critical variance flagged)

#### Step 4: Report Generator

Produces three artifacts: executive summary (Markdown), slide deck (10 structured slides), and full report with strengths, improvements, and recommended actions.

#### Step 5: Delivery

Packages all outputs with a status summary:

```json
{
  "status": "complete",
  "deliverables": {
    "executive_summary": "...",
    "slides": [...],
    "full_report": "..."
  },
  "flags": ["Revenue variance +127.6% exceeds 10% threshold..."]
}
```

### CLI Output

```
╭─ Workflow Result ───────────────────────────────────╮
│ Workflow: AI-Finance-Team                           │
│ State: completed                                    │
│ Steps: 5                                            │
╰─────────────────────────────────────────────────────╯
```

Use `--json` for machine-readable output.

### Other Workflows

**Sentiment Research**
```bash
python -m src.orchestrator.cli sentiment-research --ticker AAPL
```

**Full Finance Close** (requires PHP nexus)
```bash
python -m src.orchestrator.cli full-finance-close \
  --tenant acme \
  --period 2026-05 \
  --nexus-script bin/nexus-cli.php
```

### Architecture Notes

- **Saga pattern**: Failed steps trigger reverse-order compensation. Each step can define its own `compensate()` logic.
- **Step types**: `AgentStep` (custom agent function with input mapper), `PythonStep` (generic function), `FinanceStep` (PHP bridge via NexusConnector), `CompositeStep` (nested sub-workflow).
- **Data flow**: Step results are stored in `context.step_results[step_id]` and `context.data["step_results"][step_id]`.
- **SharedContext**: A dataclass holding company config (fiscal year, currency, targets, formats) injected into every role.
- **CSV auto-detection**: When `--raw-data` ends in `.csv`, the CLI reads the raw text into `data["raw_csv"]`; the Revenue Analyst's `_parse_csv()` handles the rest.

### Test Suite

```bash
python -m pytest tests/orchestrator/ -v --tb=short
```

Coverage: 213 tests across 11 files covering all core engine classes, roles, workflows, connectors, and CLI.

### Troubleshooting

| Symptom | Fix |
|---------|-----|
| `ModuleNotFoundError: No module named 'src'` | Run `pip install -e .` from project root |
| `php: command not found` in finance workflows | Install PHP and `composer require azaharizaman/nexus-finance-operations` |
| CSV not parsing | Ensure CSV has columns: `date,product,region,quantity,unit_price,customer_type` |
| Budget variance not showing | Pass `--data '{"budgeted_revenue": 120000}'` |
| Company name not appearing | Include `--company "Acme Corp"` flag |

## How to Contribute

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

**Important**: Please keep your pull requests small and focused.  This will make it easier to review and merge.

## Feature Requests

If you have a feature request, please open an [issue](https://github.com/virattt/quantwise/issues) and make sure it is tagged with `enhancement`.

## License

This project is licensed under the MIT License - see the LICENSE file for details.
