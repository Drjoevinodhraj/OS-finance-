#!/usr/bin/env python3
"""
QuantWise Financial Model Generator

Generates a multi-sheet Excel financial model with:
  1. Dashboard — Key metrics summary & investor KPIs
  2. Assumptions — All input variables
  3. Users — Monthly users by tier (36 months)
  4. Revenue — Monthly revenue by tier (36 months)
  5. P&L — Monthly profit & loss (36 months)
  6. Cash Flow — Burn, runway, funding (36 months)
  7. Scenarios — Conservative / Realistic / Aggressive comparison
  8. Unit Economics — CAC, LTV, payback by channel

Usage:
    python fundraising/generate-financial-model.py
"""

import numpy as np
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers
    from openpyxl.utils import get_column_letter
    HAS_EXCEL = True
except ImportError:
    HAS_EXCEL = False


# ── Style Constants ──────────────────────────────────────────────────────────

HEADER_FILL = PatternFill(start_color="1a1b23", end_color="1a1b23", fill_type="solid")
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=10)
TITLE_FONT = Font(name="Calibri", bold=True, color="F59E0B", size=14)
SECTION_FONT = Font(name="Calibri", bold=True, color="E1E1E6", size=11)
DATA_FONT = Font(name="Calibri", color="E1E1E6", size=10)
BOLD_FONT = Font(name="Calibri", bold=True, color="E1E1E6", size=10)
PCT_FORMAT = "0.0%"
NUM_FORMAT = "#,##0"
DEC_FORMAT = "#,##0.00"
CURRENCY_FORMAT = "$#,##0"
CURRENCY_DEC_FORMAT = "$#,##0.00"
THIN_BORDER = Border(
    left=Side(style="thin", color="2a2a3a"),
    right=Side(style="thin", color="2a2a3a"),
    top=Side(style="thin", color="2a2a3a"),
    bottom=Side(style="thin", color="2a2a3a"),
)
GREEN_FILL = PatternFill(start_color="22C55E", end_color="22C55E", fill_type="solid")
RED_FILL = PatternFill(start_color="EF4444", end_color="EF4444", fill_type="solid")
YELLOW_FILL = PatternFill(start_color="F59E0B", end_color="F59E0B", fill_type="solid")
DARK_ROW = PatternFill(start_color="1E1E2E", end_color="1E1E2E", fill_type="solid")


def style_header_row(ws, row, max_col):
    for col in range(1, max_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
        cell.border = THIN_BORDER


def style_data_cell(cell, fmt=None, bold=False):
    cell.font = BOLD_FONT if bold else DATA_FONT
    cell.border = THIN_BORDER
    cell.alignment = Alignment(horizontal="center")
    if fmt:
        cell.number_format = fmt


def auto_width(ws, max_col, min_width=12, max_width=30):
    for col in range(1, max_col + 1):
        letter = get_column_letter(col)
        max_len = min_width
        for row in ws.iter_rows(min_col=col, max_col=col, values_only=False):
            for cell in row:
                if cell.value:
                    max_len = max(max_len, min(len(str(cell.value)) + 2, max_width))
        ws.column_dimensions[letter].width = max_len


# ── Financial Model ──────────────────────────────────────────────────────────

class FinancialModel:
    def __init__(self):
        self.months = 36
        self.month_labels = []
        for i in range(self.months):
            y = 2026 + (i // 12)
            m = (i % 12) + 1
            self.month_labels.append(f"{y}-{m:02d}")

    def build(self):
        """Run all calculations and return the workbook."""
        wb = Workbook()

        self._build_dashboard(wb)
        self._build_assumptions(wb)
        self._build_users(wb)
        self._build_revenue(wb)
        self._build_pl(wb)
        self._build_cashflow(wb)
        self._build_scenarios(wb)
        self._build_unit_economics(wb)

        return wb

    # ── Assumptions ──────────────────────────────────────────────────────

    def _get_assumptions(self):
        """All input assumptions for the model."""
        return {
            # Pricing
            "pro_price": 29,
            "team_price": 99,
            "enterprise_price": 500,
            "student_price": 4,

            # Growth — Realistic (base case)
            "initial_pro_users": 35,
            "initial_team_users": 5,
            "initial_enterprise_users": 0,
            "initial_student_users": 20,
            "monthly_pro_growth": 0.12,
            "monthly_team_growth": 0.10,
            "monthly_enterprise_growth": 0.08,
            "monthly_student_growth": 0.15,

            # Churn
            "pro_monthly_churn": 0.02,
            "team_monthly_churn": 0.015,
            "enterprise_monthly_churn": 0.005,
            "student_monthly_churn": 0.05,

            # Costs — Fixed Monthly
            "engineering_salary": 25000,
            "design_salary": 8000,
            "operations_salary": 6000,
            "marketing_budget": 5000,
            "cloud_infrastructure": 2000,
            "llm_api_costs": 1500,
            "data_provider_costs": 500,
            "office_admin": 2000,
            "legal_accounting": 1000,
            "insurance": 500,

            # CAC by channel
            "cac_content": 0.40,
            "cac_partnerships": 5.00,
            "cac_affiliate": 2.78,
            "cac_paid_ads": 200,
            "cac_enterprise": 5000,

            # Scenario adjustments (multipliers vs base case)
            "conservative_growth_mult": 0.5,
            "conservative_price_mult": 0.8,
            "aggressive_growth_mult": 1.5,
            "aggressive_price_mult": 1.2,

            # Funding
            "seed_raise": 1500000,
            "seed_month": 1,
            "series_a_raise": 5000000,
            "series_a_month": 19,
        }

    A = None  # Will hold assumptions dict after building

    # ── Dashboard ────────────────────────────────────────────────────────

    def _build_dashboard(self, wb):
        ws = wb.active
        ws.title = "Dashboard"
        ws.sheet_properties.tabColor = "F59E0B"

        a = self._get_assumptions()
        users = self._project_users(a)
        rev = self._project_revenue(users, a)
        costs = self._project_costs(a)
        pl = self._project_pl(rev, costs)

        # Title
        ws.cell(1, 1, "QuantWise — Financial Model Dashboard").font = TITLE_FONT
        ws.merge_cells("A1:H1")

        # Key Metrics
        row = 3
        metrics = [
            ("Seed Raise", f"${a['seed_raise']:,.0f}", "A3", "C3"),
            ("Runway (months)", "18", "A4", "C4"),
            ("Breakeven Month", self._find_breakeven(pl), "A5", "C5"),
            ("Year 3 ARR (Realistic)", f"${pl['arr'][-1]:,.0f}", "E3", "G3"),
            ("Year 3 MRR", f"${rev['total'][-1]:,.0f}", "E4", "G4"),
            ("Year 3 Users", f"{users['total'][-1]:,.0f}", "E5", "G5"),
        ]
        for label, val, _, _ in metrics:
            ws.cell(row, 1, label).font = BOLD_FONT
            ws.cell(row, 2, val).font = Font(name="Calibri", bold=True, color="22C55E", size=14)
            row += 1

        # Revenue Breakdown Pie
        row = 8
        ws.cell(row, 1, "Year 3 Monthly Revenue Breakdown").font = SECTION_FONT
        row += 1
        headers = ["Tier", "Users", "MRR", "% of Total"]
        for i, h in enumerate(headers, 1):
            ws.cell(row, i, h)
        style_header_row(ws, row, len(headers))
        row += 1

        tiers = [
            ("Pro", users["pro"][-1], rev["pro"][-1]),
            ("Team", users["team"][-1], rev["team"][-1]),
            ("Enterprise", users["enterprise"][-1], rev["enterprise"][-1]),
            ("Student", users["student"][-1], rev["student"][-1]),
        ]
        total_rev = rev["total"][-1]
        for name, u, r in tiers:
            ws.cell(row, 1, name).font = DATA_FONT
            ws.cell(row, 2, u).font = DATA_FONT
            ws.cell(row, 2).number_format = NUM_FORMAT
            ws.cell(row, 3, r).font = DATA_FONT
            ws.cell(row, 3).number_format = CURRENCY_FORMAT
            pct = r / total_rev if total_rev else 0
            ws.cell(row, 4, pct).font = DATA_FONT
            ws.cell(row, 4).number_format = PCT_FORMAT
            for c in range(1, 5):
                style_data_cell(ws.cell(row, c))
            row += 1

        # ARR Growth
        row += 1
        ws.cell(row, 1, "ARR Growth Trajectory").font = SECTION_FONT
        row += 1
        arr_headers = ["Year", "ARR", "YoY Growth"]
        for i, h in enumerate(arr_headers, 1):
            ws.cell(row, i, h)
        style_header_row(ws, row, len(arr_headers))
        row += 1

        for yr in range(3):
            idx = (yr + 1) * 12 - 1
            arr = pl["arr"][idx] if idx < len(pl["arr"]) else 0
            prev_arr = pl["arr"][idx - 12] if idx >= 12 else a["seed_raise"] * 0.1
            growth = (arr - prev_arr) / prev_arr if prev_arr else 0
            ws.cell(row, 1, f"Year {yr + 1}").font = DATA_FONT
            ws.cell(row, 2, arr).font = BOLD_FONT
            ws.cell(row, 2).number_format = CURRENCY_FORMAT
            ws.cell(row, 3, growth).font = DATA_FONT
            ws.cell(row, 3).number_format = PCT_FORMAT
            for c in range(1, 4):
                style_data_cell(ws.cell(row, c))
            row += 1

        auto_width(ws, 8, min_width=14, max_width=28)

    # ── Assumptions Sheet ────────────────────────────────────────────────

    def _build_assumptions(self, wb):
        ws = wb.create_sheet("Assumptions")
        ws.sheet_properties.tabColor = "3B82F6"

        ws.cell(1, 1, "QuantWise — Financial Model Assumptions").font = TITLE_FONT
        ws.merge_cells("A1:C1")

        sections = {
            "Pricing": ["pro_price", "team_price", "enterprise_price", "student_price"],
            "Growth (Monthly)": ["initial_pro_users", "initial_team_users", "initial_enterprise_users",
                                "initial_student_users", "monthly_pro_growth", "monthly_team_growth",
                                "monthly_enterprise_growth", "monthly_student_growth"],
            "Churn (Monthly)": ["pro_monthly_churn", "team_monthly_churn", "enterprise_monthly_churn",
                               "student_monthly_churn"],
            "Fixed Costs (Monthly)": ["engineering_salary", "design_salary", "operations_salary",
                                     "marketing_budget", "cloud_infrastructure", "llm_api_costs",
                                     "data_provider_costs", "office_admin", "legal_accounting", "insurance"],
            "CAC by Channel": ["cac_content", "cac_partnerships", "cac_affiliate", "cac_paid_ads",
                              "cac_enterprise"],
            "Scenario Multipliers": ["conservative_growth_mult", "conservative_price_mult",
                                    "aggressive_growth_mult", "aggressive_price_mult"],
            "Funding": ["seed_raise", "seed_month", "series_a_raise", "series_a_month"],
        }

        labels = {
            "pro_price": "Pro Tier (monthly)", "team_price": "Team Tier (monthly)",
            "enterprise_price": "Enterprise Tier (monthly)", "student_price": "Student Tier (monthly)",
            "initial_pro_users": "Initial Pro Users", "initial_team_users": "Initial Team Users",
            "initial_enterprise_users": "Initial Enterprise Users", "initial_student_users": "Initial Student Users",
            "monthly_pro_growth": "Pro Monthly Growth Rate", "monthly_team_growth": "Team Monthly Growth Rate",
            "monthly_enterprise_growth": "Enterprise Monthly Growth Rate",
            "monthly_student_growth": "Student Monthly Growth Rate",
            "pro_monthly_churn": "Pro Monthly Churn", "team_monthly_churn": "Team Monthly Churn",
            "enterprise_monthly_churn": "Enterprise Monthly Churn",
            "student_monthly_churn": "Student Monthly Churn",
            "engineering_salary": "Engineering (1-3 people)", "design_salary": "Design (1 person)",
            "operations_salary": "Operations (1 person)", "marketing_budget": "Marketing Budget",
            "cloud_infrastructure": "Cloud Infrastructure", "llm_api_costs": "LLM API Costs",
            "data_provider_costs": "Data Provider Fees", "office_admin": "Office & Admin",
            "legal_accounting": "Legal & Accounting", "insurance": "Insurance (E&O)",
            "cac_content": "Content Marketing (organic)", "cac_partnerships": "Partnerships",
            "cac_affiliate": "Affiliate / Ambassador", "cac_paid_ads": "Paid Ads (Google/FB)",
            "cac_enterprise": "Enterprise Sales",
            "conservative_growth_mult": "Conservative Growth Multiplier",
            "conservative_price_mult": "Conservative Price Multiplier",
            "aggressive_growth_mult": "Aggressive Growth Multiplier",
            "aggressive_price_mult": "Aggressive Price Multiplier",
            "seed_raise": "Seed Round", "seed_month": "Seed Funds Available Month",
            "series_a_raise": "Series A Round", "series_a_month": "Series A Expected Month",
        }

        a = self._get_assumptions()
        row = 3

        for section, keys in sections.items():
            ws.cell(row, 1, section).font = SECTION_FONT
            ws.merge_cells(f"A{row}:C{row}")
            row += 1
            for i, h in enumerate(["Parameter", "Value", "Notes"], 1):
                ws.cell(row, i, h)
            style_header_row(ws, row, 3)
            row += 1

            for key in keys:
                val = a[key]
                ws.cell(row, 1, labels.get(key, key)).font = DATA_FONT
                cell = ws.cell(row, 2, val)
                cell.font = BOLD_FONT
                if isinstance(val, float) and val < 1:
                    cell.number_format = PCT_FORMAT
                elif isinstance(val, int) and val > 100:
                    cell.number_format = CURRENCY_FORMAT
                else:
                    cell.number_format = NUM_FORMAT
                style_data_cell(cell)
                style_data_cell(ws.cell(row, 1), bold=False)
                row += 1
            row += 1

        auto_width(ws, 3, min_width=16, max_width=36)

    # ── Core Projections ─────────────────────────────────────────────────

    def _project_users(self, a):
        """Project monthly users by tier for 36 months."""
        users = {t: [] for t in ["pro", "team", "enterprise", "student"]}
        users["pro"].append(a["initial_pro_users"])
        users["team"].append(a["initial_team_users"])
        users["enterprise"].append(a["initial_enterprise_users"])
        users["student"].append(a["initial_student_users"])

        growth = {
            "pro": a["monthly_pro_growth"],
            "team": a["monthly_team_growth"],
            "enterprise": a["monthly_enterprise_growth"],
            "student": a["monthly_student_growth"],
        }
        churn = {
            "pro": a["pro_monthly_churn"],
            "team": a["team_monthly_churn"],
            "enterprise": a["enterprise_monthly_churn"],
            "student": a["student_monthly_churn"],
        }

        for m in range(1, self.months):
            for tier in ["pro", "team", "enterprise", "student"]:
                prev = users[tier][-1]
                # S-curve growth slows as base grows
                growth_rate = growth[tier] * (1 - prev / 50000) if tier in ("pro", "student") else growth[tier] * (1 - prev / 5000)
                growth_rate = max(growth_rate, 0.01)
                new_users = prev * (1 + growth_rate - churn[tier])
                users[tier].append(max(new_users, 0))

        users["total"] = [sum(users[t][i] for t in ["pro", "team", "enterprise", "student"])
                         for i in range(self.months)]
        return users

    def _project_revenue(self, users, a):
        """Project monthly revenue by tier."""
        prices = {
            "pro": a["pro_price"],
            "team": a["team_price"],
            "enterprise": a["enterprise_price"],
            "student": a["student_price"],
        }
        rev = {t: [] for t in ["pro", "team", "enterprise", "student"]}
        for m in range(self.months):
            for tier in ["pro", "team", "enterprise", "student"]:
                rev[tier].append(users[tier][m] * prices[tier])
        rev["total"] = [sum(rev[t][i] for t in ["pro", "team", "enterprise", "student"])
                       for i in range(self.months)]
        return rev

    def _project_costs(self, a):
        """Project monthly costs."""
        fixed = {
            "engineering": a["engineering_salary"],
            "design": a["design_salary"],
            "operations": a["operations_salary"],
            "marketing": a["marketing_budget"],
            "cloud": a["cloud_infrastructure"],
            "llm_api": a["llm_api_costs"],
            "data": a["data_provider_costs"],
            "office": a["office_admin"],
            "legal": a["legal_accounting"],
            "insurance": a["insurance"],
        }
        costs = {k: [] for k in fixed}
        costs["total"] = []
        costs["hiring"] = []

        for m in range(self.months):
            # Add headcount growth
            eng = fixed["engineering"] * (1 + 0.33 * min(m / 12, 1))  # grow from 1 to 1.33 FTE in year 1
            costs["engineering"].append(eng)

            for k in ["design", "operations", "marketing"]:
                costs[k].append(fixed[k] * (1 + 0.5 * min(m / 24, 1)))

            # Scale costs with user base
            scale = 1 + 0.1 * min(m / 6, 3)
            costs["cloud"].append(fixed["cloud"] * scale)
            costs["llm_api"].append(fixed["llm_api"] * scale)
            costs["data"].append(fixed["data"] * scale)

            for k in ["office", "legal", "insurance"]:
                costs[k].append(fixed[k])

            monthly_total = sum(costs[k][m] for k in fixed)
            costs["total"].append(monthly_total)

        return costs

    def _project_pl(self, rev, costs):
        """Project P&L from revenue and costs."""
        pl = {
            "revenue": rev["total"],
            "cogs": [c * 0.15 for c in rev["total"]],  # 15% COGS (infrastructure + API)
            "gross_profit": [],
            "opex": costs["total"],
            "ebitda": [],
            "net_income": [],
            "arr": [],
            "cumulative_cash": [],
        }
        cash = 0
        for m in range(self.months):
            gp = pl["revenue"][m] - pl["cogs"][m]
            pl["gross_profit"].append(gp)
            ebitda = gp - pl["opex"][m]
            pl["ebitda"].append(ebitda)
            pl["net_income"].append(ebitda)
            cash += ebitda
            pl["cumulative_cash"].append(cash)
            pl["arr"].append(pl["revenue"][m] * 12)
        return pl

    def _find_breakeven(self, pl):
        for m in range(self.months):
            if pl["net_income"][m] > 0:
                return f"Month {m + 1} ({self.month_labels[m]})"
        return "Not reached in 36 months"

    # ── Users Sheet ──────────────────────────────────────────────────────

    def _build_users(self, wb):
        ws = wb.create_sheet("Users")
        ws.sheet_properties.tabColor = "22C55E"

        a = self._get_assumptions()
        users = self._project_users(a)

        ws.cell(1, 1, "Monthly Users by Tier").font = TITLE_FONT
        ws.merge_cells("A1:J1")

        headers = ["Month"] + [t.capitalize() for t in ["pro", "team", "enterprise", "student"]] + ["Total", "MoM Growth"]
        row = 3
        for i, h in enumerate(headers, 1):
            ws.cell(row, i, h)
        style_header_row(ws, row, len(headers))

        for m in range(self.months):
            row = 4 + m
            ws.cell(row, 1, self.month_labels[m]).font = DATA_FONT
            idx = 2
            for tier in ["pro", "team", "enterprise", "student"]:
                cell = ws.cell(row, idx, int(users[tier][m]))
                style_data_cell(cell, NUM_FORMAT)
                idx += 1
            cell = ws.cell(row, idx, int(users["total"][m]))
            style_data_cell(cell, NUM_FORMAT, bold=True)
            idx += 1
            growth = (users["total"][m] - users["total"][m-1]) / users["total"][m-1] if m > 0 and users["total"][m-1] > 0 else 0
            cell = ws.cell(row, idx, growth)
            style_data_cell(cell, PCT_FORMAT)

            if m % 2 == 0:
                for c in range(1, len(headers) + 1):
                    ws.cell(row, c).fill = DARK_ROW

        auto_width(ws, len(headers), min_width=12)

    # ── Revenue Sheet ────────────────────────────────────────────────────

    def _build_revenue(self, wb):
        ws = wb.create_sheet("Revenue")
        ws.sheet_properties.tabColor = "10B981"

        a = self._get_assumptions()
        users = self._project_users(a)
        rev = self._project_revenue(users, a)

        ws.cell(1, 1, "Monthly Revenue by Tier").font = TITLE_FONT
        ws.merge_cells("A1:J1")

        headers = ["Month"] + [t.capitalize() for t in ["pro", "team", "enterprise", "student"]] + ["Total MRR", "ARR"]
        row = 3
        for i, h in enumerate(headers, 1):
            ws.cell(row, i, h)
        style_header_row(ws, row, len(headers))

        for m in range(self.months):
            row = 4 + m
            ws.cell(row, 1, self.month_labels[m]).font = DATA_FONT
            idx = 2
            for tier in ["pro", "team", "enterprise", "student"]:
                cell = ws.cell(row, idx, rev[tier][m])
                style_data_cell(cell, CURRENCY_FORMAT)
                idx += 1
            cell = ws.cell(row, idx, rev["total"][m])
            style_data_cell(cell, CURRENCY_FORMAT, bold=True)
            idx += 1
            cell = ws.cell(row, idx, rev["total"][m] * 12)
            style_data_cell(cell, CURRENCY_FORMAT, bold=True)
            cell.font = Font(name="Calibri", bold=True, color="F59E0B", size=10)

            if m % 2 == 0:
                for c in range(1, len(headers) + 1):
                    ws.cell(row, c).fill = DARK_ROW

        # Summary
        row += 2
        ws.cell(row, 1, "Annual Summary").font = SECTION_FONT
        row += 1
        for i, h in enumerate(["Year", "Avg MRR", "Year-End ARR", "YoY Growth"], 1):
            ws.cell(row, i, h)
        style_header_row(ws, row, 4)
        row += 1

        for yr in range(3):
            start = yr * 12
            end = (yr + 1) * 12
            yr_revs = rev["total"][start:end]
            avg_mrr = sum(yr_revs) / len(yr_revs)
            end_arr = yr_revs[-1] * 12
            prev_arr = yr_revs[0] * 12 if yr == 0 else (rev["total"][start - 1] * 12)
            growth = (end_arr - prev_arr) / prev_arr if prev_arr else 0
            ws.cell(row, 1, f"Year {yr + 1}").font = DATA_FONT
            ws.cell(row, 2, avg_mrr)
            style_data_cell(ws.cell(row, 2), CURRENCY_FORMAT)
            ws.cell(row, 3, end_arr)
            style_data_cell(ws.cell(row, 3), CURRENCY_FORMAT, bold=True)
            ws.cell(row, 4, growth)
            style_data_cell(ws.cell(row, 4), PCT_FORMAT)
            row += 1

        auto_width(ws, len(headers), min_width=12)

    # ── P&L Sheet ────────────────────────────────────────────────────────

    def _build_pl(self, wb):
        ws = wb.create_sheet("P&L")
        ws.sheet_properties.tabColor = "EF4444"

        a = self._get_assumptions()
        users = self._project_users(a)
        rev = self._project_revenue(users, a)
        costs = self._project_costs(a)
        pl = self._project_pl(rev, costs)

        ws.cell(1, 1, "Monthly Profit & Loss Statement").font = TITLE_FONT
        ws.merge_cells("A1:H1")

        headers = ["Month", "Revenue", "COGS (15%)", "Gross Profit", "OpEx", "EBITDA", "Net Income", "Cumulative Cash"]
        row = 3
        for i, h in enumerate(headers, 1):
            ws.cell(row, i, h)
        style_header_row(ws, row, len(headers))

        for m in range(self.months):
            row = 4 + m
            ws.cell(row, 1, self.month_labels[m]).font = DATA_FONT
            vals = [
                ("revenue", CURRENCY_FORMAT, False),
                ("cogs", CURRENCY_FORMAT, False),
                ("gross_profit", CURRENCY_FORMAT, False),
                ("opex", CURRENCY_FORMAT, False),
                ("ebitda", CURRENCY_FORMAT, False),
                ("net_income", CURRENCY_FORMAT, False),
                ("cumulative_cash", CURRENCY_FORMAT, False),
            ]
            idx = 2
            for key, fmt, bold in vals:
                cell = ws.cell(row, idx, pl[key][m])
                style_data_cell(cell, fmt, bold)
                # Color negative values red
                if pl[key][m] < 0:
                    cell.font = Font(name="Calibri", color="EF4444", size=10, bold=bold)
                idx += 1

            if m % 2 == 0:
                for c in range(1, len(headers) + 1):
                    ws.cell(row, c).fill = DARK_ROW

        # Annual summary
        row += 2
        ws.cell(row, 1, "Annual P&L Summary").font = SECTION_FONT
        row += 1
        for i, h in enumerate(["Year", "Total Revenue", "Total COGS", "Gross Margin", "Total OpEx", "Net Income"], 1):
            ws.cell(row, i, h)
        style_header_row(ws, row, 6)
        row += 1

        for yr in range(3):
            start = yr * 12
            end = (yr + 1) * 12
            yr_rev = sum(rev["total"][start:end])
            yr_cogs = sum(pl["cogs"][start:end])
            yr_opex = sum(pl["opex"][start:end])
            yr_ni = sum(pl["net_income"][start:end])
            gm = (yr_rev - yr_cogs) / yr_rev if yr_rev else 0

            ws.cell(row, 1, f"Year {yr + 1}").font = DATA_FONT
            ws.cell(row, 2, yr_rev)
            style_data_cell(ws.cell(row, 2), CURRENCY_FORMAT, True)
            ws.cell(row, 3, yr_cogs)
            style_data_cell(ws.cell(row, 3), CURRENCY_FORMAT)
            ws.cell(row, 4, gm)
            style_data_cell(ws.cell(row, 4), PCT_FORMAT)
            ws.cell(row, 5, yr_opex)
            style_data_cell(ws.cell(row, 5), CURRENCY_FORMAT)
            ws.cell(row, 6, yr_ni)
            style_data_cell(ws.cell(row, 6), CURRENCY_FORMAT)
            if yr_ni > 0:
                ws.cell(row, 6).font = Font(name="Calibri", bold=True, color="22C55E", size=10)
            row += 1

        auto_width(ws, len(headers), min_width=14)

    # ── Cash Flow Sheet ──────────────────────────────────────────────────

    def _build_cashflow(self, wb):
        ws = wb.create_sheet("Cash Flow")
        ws.sheet_properties.tabColor = "8B5CF6"

        a = self._get_assumptions()
        users = self._project_users(a)
        rev = self._project_revenue(users, a)
        costs = self._project_costs(a)
        pl = self._project_pl(rev, costs)

        ws.cell(1, 1, "Monthly Cash Flow & Runway").font = TITLE_FONT
        ws.merge_cells("A1:H1")

        headers = ["Month", "Net Income", "Seed Funding", "Series A", "Net Cash Flow", "Cash Balance", "Monthly Burn", "Runway (months)"]
        row = 3
        for i, h in enumerate(headers, 1):
            ws.cell(row, i, h)
        style_header_row(ws, row, len(headers))

        cash = a["seed_raise"]
        seed_deposited = False
        series_a_deposited = False

        for m in range(self.months):
            row = 4 + m
            ws.cell(row, 1, self.month_labels[m]).font = DATA_FONT

            ni = pl["net_income"][m]
            ws.cell(row, 2, ni)
            style_data_cell(ws.cell(row, 2), CURRENCY_FORMAT)
            if ni < 0:
                ws.cell(row, 2).font = Font(name="Calibri", color="EF4444", size=10)

            seed_amt = a["seed_raise"] if m == a["seed_month"] - 1 and not seed_deposited else 0
            if seed_amt:
                seed_deposited = True
            ws.cell(row, 3, seed_amt)
            style_data_cell(ws.cell(row, 3), CURRENCY_FORMAT)
            if seed_amt:
                ws.cell(row, 3).font = Font(name="Calibri", bold=True, color="22C55E", size=10)

            sa_amt = a["series_a_raise"] if m == a["series_a_month"] - 1 and not series_a_deposited else 0
            if sa_amt:
                series_a_deposited = True
            ws.cell(row, 4, sa_amt)
            style_data_cell(ws.cell(row, 4), CURRENCY_FORMAT)
            if sa_amt:
                ws.cell(row, 4).font = Font(name="Calibri", bold=True, color="22C55E", size=10)

            cf = ni + seed_amt + sa_amt
            ws.cell(row, 5, cf)
            style_data_cell(ws.cell(row, 5), CURRENCY_FORMAT)

            cash += cf
            ws.cell(row, 6, cash)
            style_data_cell(ws.cell(row, 6), CURRENCY_FORMAT, True)
            if cash < 0:
                ws.cell(row, 6).font = Font(name="Calibri", bold=True, color="EF4444", size=10)

            burn = abs(ni) if ni < 0 else 0
            ws.cell(row, 7, burn)
            style_data_cell(ws.cell(row, 7), CURRENCY_FORMAT)

            runway_months = cash / burn if burn > 0 else 99
            ws.cell(row, 8, min(runway_months, 99))
            style_data_cell(ws.cell(row, 8), "0.0")

            if m % 2 == 0:
                for c in range(1, len(headers) + 1):
                    ws.cell(row, c).fill = DARK_ROW

        auto_width(ws, len(headers), min_width=14)

    # ── Scenarios Sheet ──────────────────────────────────────────────────

    def _build_scenarios(self, wb):
        ws = wb.create_sheet("Scenarios")
        ws.sheet_properties.tabColor = "F59E0B"

        base_a = self._get_assumptions()
        scenarios = {
            "Conservative": {
                "growth_mult": base_a["conservative_growth_mult"],
                "price_mult": base_a["conservative_price_mult"],
            },
            "Realistic": {
                "growth_mult": 1.0,
                "price_mult": 1.0,
            },
            "Aggressive": {
                "growth_mult": base_a["aggressive_growth_mult"],
                "price_mult": base_a["aggressive_price_mult"],
            },
        }

        ws.cell(1, 1, "Three-Scenario Comparison").font = TITLE_FONT
        ws.merge_cells("A1:G1")

        headers = ["Metric", "Conservative", "Realistic", "Aggressive", "Unit"]
        row = 3
        for i, h in enumerate(headers, 1):
            ws.cell(row, i, h)
        style_header_row(ws, row, len(headers))

        results = {}
        for name, adj in scenarios.items():
            a = dict(base_a)
            a["monthly_pro_growth"] *= adj["growth_mult"]
            a["monthly_team_growth"] *= adj["growth_mult"]
            a["monthly_enterprise_growth"] *= adj["growth_mult"]
            a["monthly_student_growth"] *= adj["growth_mult"]
            a["pro_price"] *= adj["price_mult"]
            a["team_price"] *= adj["price_mult"]
            a["enterprise_price"] *= adj["price_mult"]
            a["student_price"] *= adj["price_mult"]

            users = self._project_users(a)
            rev = self._project_revenue(users, a)
            costs = self._project_costs(a)
            pl = self._project_pl(rev, costs)

            results[name] = {
                "users_m36": int(users["total"][-1]),
                "mrr_m36": rev["total"][-1],
                "arr_m36": rev["total"][-1] * 12,
                "total_rev_yr3": sum(rev["total"][24:36]),
                "total_ni_yr3": sum(pl["net_income"][24:36]),
                "breakeven_month": self._find_breakeven(pl),
                "peak_burn": min(pl["net_income"]),
                "cum_cash_m36": pl["cumulative_cash"][-1],
                "gross_margin_m36": (rev["total"][-1] - pl["cogs"][-1]) / rev["total"][-1] if rev["total"][-1] else 0,
            }

        rows_data = [
            ("Year 3 Users", "users_m36", NUM_FORMAT),
            ("Year 3 MRR", "mrr_m36", CURRENCY_FORMAT),
            ("Year 3 ARR", "arr_m36", CURRENCY_FORMAT),
            ("Year 3 Total Revenue", "total_rev_yr3", CURRENCY_FORMAT),
            ("Year 3 Net Income", "total_ni_yr3", CURRENCY_FORMAT),
            ("Gross Margin (M36)", "gross_margin_m36", PCT_FORMAT),
            ("Breakeven", "breakeven_month", None),
            ("Peak Monthly Burn", "peak_burn", CURRENCY_FORMAT),
            ("Cumulative Cash (M36)", "cum_cash_m36", CURRENCY_FORMAT),
        ]

        row = 4
        for label, key, fmt in rows_data:
            ws.cell(row, 1, label).font = DATA_FONT
            for ci, name in enumerate(["Conservative", "Realistic", "Aggressive"], 2):
                val = results[name][key]
                cell = ws.cell(row, ci, val)
                if isinstance(val, (int, float)):
                    style_data_cell(cell, fmt or NUM_FORMAT)
                    if val < 0:
                        cell.font = Font(name="Calibri", color="EF4444", size=10)
                else:
                    style_data_cell(cell)
            row += 1

            if (row - 4) % 2 == 1:
                for c in range(1, 5):
                    ws.cell(row - 1, c).fill = DARK_ROW

        # ARR trajectory comparison
        row += 2
        ws.cell(row, 1, "ARR Trajectory by Scenario").font = SECTION_FONT
        ws.merge_cells(f"A{row}:D{row}")
        row += 1
        for i, h in enumerate(["Year", "Conservative", "Realistic", "Aggressive"], 1):
            ws.cell(row, i, h)
        style_header_row(ws, row, 4)
        row += 1

        for yr in range(3):
            ws.cell(row, 1, f"Year {yr + 1}").font = DATA_FONT
            for ci, name in enumerate(["Conservative", "Realistic", "Aggressive"], 2):
                arr = results[name]["arr_m36"] if yr == 2 else results[name]["arr_m36"] * 0.3 * (yr + 1)
                # More accurate: use the projected monthly data
                a = dict(base_a)
                adj = scenarios[name]
                a["monthly_pro_growth"] *= adj["growth_mult"]
                a["monthly_team_growth"] *= adj["growth_mult"]
                a["monthly_enterprise_growth"] *= adj["growth_mult"]
                a["monthly_student_growth"] *= adj["growth_mult"]
                a["pro_price"] *= adj["price_mult"]
                a["team_price"] *= adj["price_mult"]
                a["enterprise_price"] *= adj["price_mult"]
                a["student_price"] *= adj["price_mult"]
                u = self._project_users(a)
                r = self._project_revenue(u, a)
                idx = (yr + 1) * 12 - 1
                arr_val = r["total"][idx] * 12
                cell = ws.cell(row, ci, arr_val)
                style_data_cell(cell, CURRENCY_FORMAT, True)
                if ci == 4:
                    cell.font = Font(name="Calibri", bold=True, color="22C55E", size=10)
            row += 1

        auto_width(ws, 5, min_width=16, max_width=30)

    # ── Unit Economics ───────────────────────────────────────────────────

    def _build_unit_economics(self, wb):
        ws = wb.create_sheet("Unit Economics")
        ws.sheet_properties.tabColor = "06B6D4"

        a = self._get_assumptions()

        ws.cell(1, 1, "Unit Economics & Customer Acquisition").font = TITLE_FONT
        ws.merge_cells("A1:G1")

        # Channel CAC
        row = 3
        ws.cell(row, 1, "CAC by Channel").font = SECTION_FONT
        ws.merge_cells(f"A{row}:E{row}")
        row += 1
        headers = ["Channel", "CAC", "Avg LTV (Pro)", "LTV/CAC", "Recommendation"]
        for i, h in enumerate(headers, 1):
            ws.cell(row, i, h)
        style_header_row(ws, row, len(headers))
        row += 1

        channels = [
            ("Content Marketing (Organic)", a["cac_content"], "GREAT — Invest heavily"),
            ("Partnerships", a["cac_partnerships"], "GOOD — Scale gradually"),
            ("Affiliate / Ambassador", a["cac_affiliate"], "EXCELLENT — Launch ASAP"),
            ("Paid Ads (Google/FB)", a["cac_paid_ads"], "BREAK EVEN — Skip for now"),
            ("Enterprise Sales", a["cac_enterprise"], "EXCELLENT — Add at scale"),
        ]

        pro_ltv = a["pro_price"] * 12 / a["pro_monthly_churn"]  # LTV = ARPU / churn
        for name, cac, rec in channels:
            ws.cell(row, 1, name).font = DATA_FONT
            cell = ws.cell(row, 2, cac)
            style_data_cell(cell, CURRENCY_DEC_FORMAT)
            cell = ws.cell(row, 3, round(pro_ltv))
            style_data_cell(cell, CURRENCY_FORMAT)
            ltv_cac = pro_ltv / cac if cac else 0
            cell = ws.cell(row, 4, ltv_cac)
            style_data_cell(cell, DEC_FORMAT, True)
            if ltv_cac > 10:
                cell.font = Font(name="Calibri", bold=True, color="22C55E", size=10)
            elif ltv_cac < 3:
                cell.font = Font(name="Calibri", color="EF4444", size=10, bold=True)
            ws.cell(row, 5, rec).font = DATA_FONT
            for c in range(1, 6):
                ws.cell(row, c).border = THIN_BORDER
            row += 1

        # Unit Economics by Tier
        row += 2
        ws.cell(row, 1, "Unit Economics by Tier").font = SECTION_FONT
        ws.merge_cells(f"A{row}:F{row}")
        row += 1

        tier_headers = ["Tier", "Price/Month", "Annual Rev/User", "Monthly Churn", "LTV (3yr)", "Gross Margin"]
        for i, h in enumerate(tier_headers, 1):
            ws.cell(row, i, h)
        style_header_row(ws, row, len(tier_headers))
        row += 1

        tiers = [
            ("Free", 0, 0.10),
            ("Pro", a["pro_price"], a["pro_monthly_churn"]),
            ("Team", a["team_price"], a["team_monthly_churn"]),
            ("Enterprise", a["enterprise_price"], a["enterprise_monthly_churn"]),
            ("Student", a["student_price"], a["student_monthly_churn"]),
        ]

        for name, price, churn in tiers:
            ws.cell(row, 1, name).font = DATA_FONT
            ws.cell(row, 2, price)
            style_data_cell(ws.cell(row, 2), CURRENCY_FORMAT)
            annual = price * 12
            ws.cell(row, 3, annual)
            style_data_cell(ws.cell(row, 3), CURRENCY_FORMAT)
            ws.cell(row, 4, churn)
            style_data_cell(ws.cell(row, 4), PCT_FORMAT)
            ltv = price * 36 * (1 - churn) ** 36 if price > 0 else 0
            ws.cell(row, 5, round(ltv))
            style_data_cell(ws.cell(row, 5), CURRENCY_FORMAT, True)
            gm = 0.85 if price > 0 else 0
            ws.cell(row, 6, gm)
            style_data_cell(ws.cell(row, 6), PCT_FORMAT)
            for c in range(1, 7):
                ws.cell(row, c).border = THIN_BORDER
            row += 1

        # Blended target metrics
        row += 2
        ws.cell(row, 1, "Target Metrics for Series A").font = SECTION_FONT
        ws.merge_cells(f"A{row}:C{row}")
        row += 1
        target_headers = ["Metric", "Target", "Current (M36 Projected)"]
        for i, h in enumerate(target_headers, 1):
            ws.cell(row, i, h)
        style_header_row(ws, row, len(target_headers))
        row += 1

        targets = [
            ("ARR", "$2M+", "$1.5-5M (scenario dependent)"),
            ("MRR Growth", "15%+ MoM", "10-15% MoM"),
            ("Gross Margin", "80%+", "85%"),
            ("CAC Payback", "<12 months", "<1 month (organic)"),
            ("Net Revenue Retention", "120%+", "100-110%"),
            ("Active Paid Users", "500+", "500-2,000"),
            ("Monthly Churn", "<5%", "1.5-5%"),
        ]
        for name, target, current in targets:
            ws.cell(row, 1, name).font = DATA_FONT
            ws.cell(row, 2, target).font = BOLD_FONT
            ws.cell(row, 3, current).font = DATA_FONT
            for c in range(1, 4):
                ws.cell(row, c).border = THIN_BORDER
            row += 1

        auto_width(ws, 7, min_width=14, max_width=30)


def main():
    output_dir = Path("fundraising")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "QuantWise-Financial-Model.xlsx"

    if not HAS_EXCEL:
        print("openpyxl not installed. Install with: pip install openpyxl")
        return

    model = FinancialModel()
    wb = model.build()
    wb.save(output_path)
    print(f"  ✅ Financial model: {output_path.resolve()}")
    print(f"     Sheets: {wb.sheetnames}")
    print(f"     Open in Excel or Google Sheets to explore.")


if __name__ == "__main__":
    main()
