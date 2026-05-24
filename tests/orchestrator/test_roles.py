from __future__ import annotations

from src.orchestrator.roles.shared_context import SharedContext
from src.orchestrator.roles.revenue_analyst import revenue_analyst_role
from src.orchestrator.roles.financial_controller import financial_controller_role
from src.orchestrator.roles.report_generator import report_generator_role
from src.orchestrator.roles.cogs_analyst import cogs_analyst_role
from src.orchestrator.roles.opex_analyst import opex_analyst_role
from src.orchestrator.roles.fpna_analyst import fpna_analyst_role


SAMPLE_TRANSACTIONS = [
    {"id": "T1", "product": "Widget Pro", "region": "NA", "amount": 100000, "period": "2026-Q1", "customer_type": "Enterprise"},
    {"id": "T2", "product": "Widget Basic", "region": "EU", "amount": 40000, "period": "2026-Q1", "customer_type": "SMB"},
    {"id": "T3", "product": "Widget Pro", "region": "NA", "amount": 120000, "period": "2026-Q1", "customer_type": "Enterprise"},
]

SHARED_CONTEXT = SharedContext(
    company_name="Acme Corp",
    current_period="Q1 2026",
    comparison_period="2025-Q1",
)


class TestRevenueAnalystRole:
    def test_calculates_total_revenue(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": SHARED_CONTEXT.to_dict(),
        })
        assert result["total_revenue"] == 260000

    def test_breaks_down_by_product(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert result["revenue_by_product"]["Widget Pro"] == 220000
        assert result["revenue_by_product"]["Widget Basic"] == 40000

    def test_breaks_down_by_region(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert result["revenue_by_region"]["NA"] == 220000
        assert result["revenue_by_region"]["EU"] == 40000

    def test_tracks_customer_type(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert result["revenue_by_customer"]["Enterprise"] == 220000
        assert result["revenue_by_customer"]["SMB"] == 40000

    def test_calculates_transaction_count(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert result["transaction_count"] == 3

    def test_calculates_average_ticket(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert abs(result["average_ticket"] - 260000 / 3) < 0.01

    def test_handles_empty_transactions(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": []},
            "shared_context": {},
        })
        assert result["total_revenue"] == 0
        assert result["transaction_count"] == 0
        assert any("No product data" in f for f in result["flags"])

    def test_role_label(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert result["role"] == "Revenue Analyst"

    def test_product_breakdown_list(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert len(result["product_breakdown"]) == 2
        assert result["product_breakdown"][0]["name"] == "Widget Pro"

    def test_handles_quantity_times_price_format(self):
        result = revenue_analyst_role({
            "raw_data": {
                "transactions": [
                    {"product": "X", "region": "NA", "quantity": 10, "unit_price": 100, "period": "2026-Q1"},
                ]
            },
            "shared_context": {},
        })
        assert result["total_revenue"] == 1000

    def test_parses_csv_string(self):
        csv_data = "date,product,region,quantity,unit_price,customer_type\n2024-01-01,A,North,5,100.00,Enterprise\n"
        result = revenue_analyst_role({
            "raw_data": {},
            "raw_csv": csv_data,
            "shared_context": {},
        })
        assert result["total_revenue"] == 500
        assert result["transaction_count"] == 1

    def test_has_recommendations(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert len(result["recommendations"]) >= 1

    def test_has_data_quality_score(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert result["data_quality"] == 100


class TestFinancialControllerRole:
    def test_verifies_revenue(self):
        result = financial_controller_role({
            "revenue_analysis": {
                "total_revenue": 260000,
                "revenue_by_product": {"Widget Pro": 220000, "Widget Basic": 40000},
                "monthly_revenue": {"2026-01": 100000, "2026-02": 160000},
                "records_processed": 3,
            },
            "budget_data": {"budgeted_revenue": 300000},
        })
        assert result["verification_status"] == "verified"

    def test_calculates_budget_variance(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 260000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        var = result["variances"]["actual_vs_budget"]
        assert var["actual"] == 260000
        assert var["budget"] == 300000
        assert round(var["variance_pct"], 1) == -13.3

    def test_flags_variance_over_10(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 260000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        assert any("10%" in f for f in result["flags"])

    def test_flags_variance_over_5_but_under_10(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 278000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        var = result["variances"]["actual_vs_budget"]["variance_pct"]
        assert -10 < var < -5
        assert any("5%" in f for f in result["flags"])

    def test_no_flags_when_variance_under_5(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 290000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        assert len(result["flags"]) == 0

    def test_variance_direction_favorable(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 330000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        assert result["variances"]["actual_vs_budget"]["direction"] == "favorable"

    def test_variance_direction_unfavorable(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 250000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        assert result["variances"]["actual_vs_budget"]["direction"] == "unfavorable"

    def test_certification_approved_when_no_critical(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 290000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        assert result["certification"] == "approved"

    def test_certification_requires_review_with_high_variance(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 200000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        assert result["certification"] == "requires_review"

    def test_reconciles_product_revenue(self):
        result = financial_controller_role({
            "revenue_analysis": {
                "total_revenue": 260000,
                "revenue_by_product": {"Widget Pro": 220000, "Widget Basic": 40000},
                "monthly_revenue": {"2026-01": 100000, "2026-02": 160000},
            },
            "budget_data": {},
        })
        assert len(result["reconciliations"]) >= 1

    def test_role_label(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 1000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {},
        })
        assert result["role"] == "Financial Controller"

    def test_exceptions_list(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 260000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        assert len(result["exceptions"]) > 0


class TestFinancialControllerRoleExtended:
    def test_generates_report(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 260000, "revenue_by_product": {"A": 260000},
                                 "monthly_revenue": {"2026-01": 260000}},
            "budget_data": {"budgeted_revenue": 300000},
            "shared_context": {"company_name": "Acme", "current_period": "Q1"},
        })
        assert "report" in result
        assert "# Financial Control Report" in result["report"]
        assert "Variance Analysis" in result["report"]

    def test_generates_handoff(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 260000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        assert "handoff" in result
        assert "Report Generator" in result["handoff"]

    def test_confidence_high(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 290000, "data_quality": 100,
                                 "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        assert result["confidence"] == "high"

    def test_confidence_low_on_calc_errors(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 260000, "revenue_by_product": {"A": 200000},
                                 "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        assert result["confidence"] == "low"

    def test_certification_rejected_on_calc_error(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 260000, "revenue_by_product": {"A": 200000},
                                 "monthly_revenue": {"2026-01": 200000}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        assert result["certification"] == "rejected"
        assert result["rejected_reason"] is not None

    def test_materiality_assessment(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 260000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        assert "materiality" in result
        assert "status" in result["materiality"]

    def test_audit_trail_entries(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 260000, "revenue_by_product": {"A": 260000},
                                 "monthly_revenue": {"2026-01": 260000}},
            "budget_data": {"budgeted_revenue": 300000},
            "prior_actuals": {"total_revenue": 220000},
        })
        assert "audit_trail" in result
        assert len(result["audit_trail"]) >= 3

    def test_period_comparison(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 260000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
            "prior_actuals": {"total_revenue": 220000},
        })
        assert "vs_prior_period" in result["variances"]
        assert result["variances"]["vs_prior_period"]["change_pct"] > 0

    def test_continuous_improvement(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 260000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {},
        })
        assert "continuous_improvement" in result
        assert isinstance(result["continuous_improvement"], list)

    def test_variance_severity_levels(self):
        result = financial_controller_role({
            "revenue_analysis": {"total_revenue": 260000, "revenue_by_product": {}, "monthly_revenue": {}},
            "budget_data": {"budgeted_revenue": 300000},
        })
        severity = result["variances"]["actual_vs_budget"]["severity"]
        assert severity["level"] == "orange"


class TestReportGeneratorRole:
    def test_generates_executive_summary(self):
        result = report_generator_role({
            "revenue_analysis": {
                "total_revenue": 127850, "transaction_count": 25, "average_ticket": 5114,
                "revenue_by_product": {}, "region_breakdown": [], "customer_breakdown": [],
                "monthly_revenue": {}, "monthly_breakdown": [], "product_breakdown": [],
                "flags": [], "recommendations": [], "data_quality": 100,
            },
            "controller_output": {"variances": {}, "flags": [], "exceptions": [],
                                   "verification_status": "verified", "certification": "approved"},
            "shared_context": {"company_name": "Acme Corp", "current_period": "Q1 2024", "currency": "USD"},
        })
        assert "Acme Corp" in result["executive_summary"]
        assert "127,850" in result["executive_summary"] or "127850" in result["executive_summary"]

    def test_generates_product_rows(self):
        result = report_generator_role({
            "revenue_analysis": {
                "total_revenue": 100000,
                "revenue_by_product": {"A": 60000, "B": 40000},
                "product_breakdown": [{"name": "A", "revenue": 60000, "pct": 60.0},
                                       {"name": "B", "revenue": 40000, "pct": 40.0}],
                "region_breakdown": [], "customer_breakdown": [],
                "monthly_revenue": {}, "monthly_breakdown": [],
                "flags": [], "recommendations": [], "data_quality": 100,
            },
            "controller_output": {"variances": {}, "flags": [], "exceptions": [],
                                   "verification_status": "verified", "certification": "approved"},
            "shared_context": {"company_name": "C", "current_period": "P", "currency": "USD"},
        })
        assert len(result["product_rows"]) == 2

    def test_generates_slides(self):
        result = report_generator_role({
            "revenue_analysis": {
                "total_revenue": 1000, "transaction_count": 5, "average_ticket": 200,
                "revenue_by_product": {"X": 1000},
                "product_breakdown": [{"name": "X", "revenue": 1000, "pct": 100.0}],
                "region_breakdown": [{"name": "NA", "revenue": 1000, "pct": 100.0}],
                "customer_breakdown": [{"name": "Ent", "revenue": 1000, "pct": 100.0}],
                "monthly_revenue": {"Jan": 500, "Feb": 500},
                "monthly_breakdown": [{"month": "Jan", "revenue": 500, "pct": 50.0},
                                       {"month": "Feb", "revenue": 500, "pct": 50.0}],
                "flags": [], "recommendations": ["Grow X"], "data_quality": 100,
            },
            "controller_output": {
                "variances": {"actual_vs_budget": {"actual": 1000, "budget": 900, "variance_pct": 11.1, "direction": "favorable"}},
                "flags": [], "exceptions": [], "verification_status": "verified", "certification": "approved",
            },
            "shared_context": {"company_name": "C", "current_period": "P", "currency": "USD"},
        })
        assert len(result["slides"]) >= 4
        assert result["slides"][0]["title"] == "C — P Financial Review"

    def test_includes_flags_in_summary(self):
        result = report_generator_role({
            "revenue_analysis": {
                "total_revenue": 1000, "transaction_count": 1, "average_ticket": 1000,
                "revenue_by_product": {}, "product_breakdown": [], "region_breakdown": [],
                "customer_breakdown": [], "monthly_revenue": {}, "monthly_breakdown": [],
                "flags": ["Revenue drop detected"], "recommendations": [], "data_quality": 100,
            },
            "controller_output": {"variances": {}, "flags": [], "exceptions": [],
                                   "verification_status": "verified", "certification": "approved"},
            "shared_context": {"company_name": "C", "current_period": "P", "currency": "USD"},
        })
        assert "Revenue drop detected" in result["executive_summary"]

    def test_has_strengths_and_improvements(self):
        result = report_generator_role({
            "revenue_analysis": {
                "total_revenue": 1000, "transaction_count": 1, "average_ticket": 1000,
                "revenue_by_product": {"X": 1000},
                "product_breakdown": [{"name": "X", "revenue": 1000, "pct": 100.0}],
                "region_breakdown": [{"name": "NA", "revenue": 1000, "pct": 100.0}],
                "customer_breakdown": [], "monthly_revenue": {}, "monthly_breakdown": [],
                "flags": [], "recommendations": [], "data_quality": 100,
            },
            "controller_output": {"variances": {}, "flags": [], "exceptions": [],
                                   "verification_status": "verified", "certification": "approved"},
            "shared_context": {"company_name": "C", "current_period": "P", "currency": "USD"},
        })
        assert isinstance(result["strengths"], list)
        assert isinstance(result["improvements"], list)

    def test_role_label(self):
        result = report_generator_role({
            "revenue_analysis": {
                "total_revenue": 100, "transaction_count": 1, "average_ticket": 100,
                "revenue_by_product": {}, "product_breakdown": [], "region_breakdown": [],
                "customer_breakdown": [], "monthly_revenue": {}, "monthly_breakdown": [],
                "flags": [], "recommendations": [], "data_quality": 100,
            },
            "controller_output": {"variances": {}, "flags": [], "exceptions": [],
                                   "verification_status": "verified", "certification": "approved"},
            "shared_context": {},
        })
        assert result["role"] == "Report Generator"


class TestRevenueAnalystRoleExtended:
    def test_generates_report(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": SHARED_CONTEXT.to_dict(),
        })
        assert "report" in result
        assert "# Revenue Analysis Report" in result["report"]
        assert "Executive Summary" in result["report"]

    def test_generates_handoff(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": SHARED_CONTEXT.to_dict(),
        })
        assert "handoff" in result
        assert "Financial Controller" in result["handoff"]

    def test_continuous_improvement(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert "continuous_improvement" in result
        assert isinstance(result["continuous_improvement"], list)

    def test_top_drivers_includes_products(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert "top_drivers" in result
        assert len(result["top_drivers"]) >= 1

    def test_growth_rates_in_result(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert "growth_rates" in result

    def test_date_range_in_result(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert "date_range" in result

    def test_revenue_per_customer(self):
        result = revenue_analyst_role({
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "shared_context": {},
        })
        assert "revenue_per_customer" in result

    def test_handles_return_transactions(self):
        tx = list(SAMPLE_TRANSACTIONS)
        tx.append({"id": "T4", "product": "Widget Pro", "region": "NA",
                    "amount": -5000, "type": "return", "period": "2026-Q1",
                    "customer_type": "Enterprise"})
        result = revenue_analyst_role({
            "raw_data": {"transactions": tx},
            "shared_context": SHARED_CONTEXT.to_dict(),
        })
        assert result["total_returns"] == 5000
        assert result["total_revenue"] < 260000

    def test_exclusion_reasons_tracked(self):
        tx = list(SAMPLE_TRANSACTIONS)
        tx.append({"id": "T4", "no_amount": True})
        result = revenue_analyst_role({
            "raw_data": {"transactions": tx},
            "shared_context": {},
        })
        assert result["records_excluded"] >= 1
        assert len(result["exclusion_reasons"]) >= 1


class TestSharedContext:
    def test_to_dict_contains_all_keys(self):
        ctx = SharedContext(company_name="Test Inc")
        d = ctx.to_dict()
        assert d["company_name"] == "Test Inc"
        assert d["base_currency"] == "USD"
        assert "definitions" in d

    def test_to_dict_contains_new_fields(self):
        ctx = SharedContext(company_name="Test Inc", industry="SaaS")
        d = ctx.to_dict()
        assert d["industry"] == "SaaS"
        assert "growth_targets" in d
        assert "variance_thresholds" in d
        assert "geographic_regions" in d
        assert "customer_segments" in d
        assert "branding_colors" in d
        assert "depreciation_useful_lives" in d
        assert "revenue_reserves" in d
        assert "capitalization_thresholds" in d
        assert "audit_trail_format" in d
        assert "product_lines" in d

    def test_from_dict_restores(self):
        original = SharedContext(company_name="Acme")
        restored = SharedContext.from_dict(original.to_dict())
        assert restored.company_name == "Acme"
        assert restored.base_currency == "USD"

    def test_classify_variance_green(self):
        ctx = SharedContext()
        result = ctx.classify_variance(3.0)
        assert result["level"] == "green"

    def test_classify_variance_yellow(self):
        ctx = SharedContext()
        result = ctx.classify_variance(7.0)
        assert result["level"] == "yellow"

    def test_classify_variance_orange(self):
        ctx = SharedContext()
        result = ctx.classify_variance(15.0)
        assert result["level"] == "orange"

    def test_classify_variance_red(self):
        ctx = SharedContext()
        result = ctx.classify_variance(25.0)
        assert result["level"] == "red"

    def test_format_currency(self):
        ctx = SharedContext()
        assert ctx.format_currency(1234567) == "$1,234,567"

    def test_format_pct(self):
        ctx = SharedContext()
        assert ctx.format_pct(15.3) == "15.3%"

    def test_format_number_millions(self):
        ctx = SharedContext()
        assert "M" in ctx.format_number(1234567)

    def test_format_growth_positive(self):
        ctx = SharedContext()
        assert ctx.format_growth(18.3) == "+18.3%"

    def test_format_growth_negative(self):
        ctx = SharedContext()
        assert ctx.format_growth(-5.2) == "-5.2%"

    def test_default_definitions(self):
        ctx = SharedContext()
        assert "Revenue" in ctx.definitions
        assert "COGS" in ctx.definitions
        assert "EBITDA" in ctx.definitions


COGS_TRANSACTIONS = [
    {"id": "C1", "product": "Widget Pro", "region": "NA", "material_cost": 30000, "labor_cost": 10000, "overhead_cost": 5000, "period": "2026-Q1", "type": "cogs", "quantity": 100},
    {"id": "C2", "product": "Widget Basic", "region": "EU", "material_cost": 10000, "labor_cost": 5000, "overhead_cost": 2000, "period": "2026-Q1", "type": "cogs", "quantity": 80},
]


class TestCogsAnalystRole:
    def test_calculates_total_cogs(self):
        result = cogs_analyst_role({
            "raw_data": {"transactions": COGS_TRANSACTIONS},
            "revenue_analysis": {"total_revenue": 260000},
        })
        assert result["total_cogs"] == 62000

    def test_calculates_gross_margin(self):
        result = cogs_analyst_role({
            "raw_data": {"transactions": COGS_TRANSACTIONS},
            "revenue_analysis": {"total_revenue": 260000},
        })
        assert result["gross_margin_pct"] == 76.2

    def test_breaks_down_by_category(self):
        result = cogs_analyst_role({
            "raw_data": {"transactions": COGS_TRANSACTIONS},
            "revenue_analysis": {"total_revenue": 260000},
        })
        assert result["material_costs"] == 40000
        assert result["labor_costs"] == 15000
        assert result["overhead_costs"] == 7000

    def test_has_product_breakdown(self):
        result = cogs_analyst_role({
            "raw_data": {"transactions": COGS_TRANSACTIONS,
                         "cost_data": {"budgeted_cogs": 70000}},
            "revenue_analysis": {"total_revenue": 260000, "revenue_by_product": {"Widget Pro": 220000, "Widget Basic": 40000}},
        })
        assert len(result["product_breakdown"]) == 2

    def test_cogs_variance(self):
        result = cogs_analyst_role({
            "raw_data": {"transactions": COGS_TRANSACTIONS,
                         "cost_data": {"budgeted_cogs": 70000}},
            "revenue_analysis": {"total_revenue": 260000},
        })
        assert result["cogs_variance"]["variance_pct"] == -11.4

    def test_handles_empty_transactions(self):
        result = cogs_analyst_role({
            "raw_data": {"transactions": []},
            "revenue_analysis": {"total_revenue": 0},
        })
        assert result["total_cogs"] == 0
        assert any("No COGS" in f for f in result["flags"])

    def test_generates_report(self):
        result = cogs_analyst_role({
            "raw_data": {"transactions": COGS_TRANSACTIONS},
            "revenue_analysis": {"total_revenue": 260000},
            "shared_context": {"company_name": "Test Corp", "current_period": "Q1"},
        })
        assert "report" in result
        assert "# COGS Analysis Report" in result["report"]

    def test_generates_handoff(self):
        result = cogs_analyst_role({
            "raw_data": {"transactions": COGS_TRANSACTIONS},
            "revenue_analysis": {"total_revenue": 260000},
        })
        assert "handoff" in result
        assert "Financial Controller" in result["handoff"]

    def test_role_label(self):
        result = cogs_analyst_role({
            "raw_data": {"transactions": COGS_TRANSACTIONS},
            "revenue_analysis": {"total_revenue": 260000},
        })
        assert result["role"] == "COGS Analyst"


OPEX_TRANSACTIONS = [
    {"id": "O1", "expense_category": "sales_marketing", "amount": 25000, "period": "2026-Q1", "department": "Sales"},
    {"id": "O2", "expense_category": "rd", "amount": 15000, "period": "2026-Q1", "department": "Engineering"},
    {"id": "O3", "expense_category": "general_admin", "amount": 8000, "period": "2026-Q1", "department": "Admin"},
    {"id": "O4", "expense_category": "facilities", "amount": 5000, "period": "2026-Q1", "department": "Admin"},
]


class TestOpexAnalystRole:
    def test_calculates_total_opex(self):
        result = opex_analyst_role({
            "raw_data": {"transactions": OPEX_TRANSACTIONS},
            "revenue_analysis": {"total_revenue": 260000},
        })
        assert result["total_opex"] == 53000

    def test_calculates_operating_margin(self):
        result = opex_analyst_role({
            "raw_data": {"transactions": OPEX_TRANSACTIONS},
            "revenue_analysis": {"total_revenue": 260000},
        })
        assert result["operating_margin"] == 79.6

    def test_breaks_down_by_category(self):
        result = opex_analyst_role({
            "raw_data": {"transactions": OPEX_TRANSACTIONS},
            "revenue_analysis": {"total_revenue": 260000},
        })
        assert result["opex_by_category"]["sales_marketing"] == 25000
        assert result["opex_by_category"]["rd"] == 15000

    def test_has_department_breakdown(self):
        result = opex_analyst_role({
            "raw_data": {"transactions": OPEX_TRANSACTIONS},
            "revenue_analysis": {"total_revenue": 260000},
        })
        assert len(result["department_breakdown"]) == 3

    def test_opex_variance(self):
        result = opex_analyst_role({
            "raw_data": {"transactions": OPEX_TRANSACTIONS,
                         "expense_data": {"budgeted_opex": 60000}},
            "revenue_analysis": {"total_revenue": 260000},
        })
        assert result["opex_variance"]["variance_pct"] == -11.7

    def test_handles_empty_transactions(self):
        result = opex_analyst_role({
            "raw_data": {"transactions": []},
            "revenue_analysis": {"total_revenue": 0},
        })
        assert result["total_opex"] == 0
        assert any("No OpEx" in f for f in result["flags"])

    def test_generates_report(self):
        result = opex_analyst_role({
            "raw_data": {"transactions": OPEX_TRANSACTIONS},
            "revenue_analysis": {"total_revenue": 260000},
            "shared_context": {"company_name": "Test Corp", "current_period": "Q1"},
        })
        assert "report" in result
        assert "# Operating Expense Analysis Report" in result["report"]

    def test_generates_handoff(self):
        result = opex_analyst_role({
            "raw_data": {"transactions": OPEX_TRANSACTIONS},
            "revenue_analysis": {"total_revenue": 260000},
        })
        assert "handoff" in result
        assert "Financial Controller" in result["handoff"]

    def test_role_label(self):
        result = opex_analyst_role({
            "raw_data": {"transactions": OPEX_TRANSACTIONS},
            "revenue_analysis": {"total_revenue": 260000},
        })
        assert result["role"] == "OpEx Analyst"


FPNA_REVENUE_ANALYSIS = {
    "total_revenue": 260000,
    "revenue_by_product": {"A": 160000, "B": 100000},
    "growth_rates": {"overall": 12.5},
}
FPNA_COGS_ANALYSIS = {"total_cogs": 62000, "gross_profit": 198000, "gross_margin_pct": 76.2}
FPNA_OPEX_ANALYSIS = {"total_opex": 53000, "operating_income": 145000, "operating_margin": 55.8}


class TestFpnaAnalystRole:
    def test_calculates_kpis(self):
        result = fpna_analyst_role({
            "raw_data": {},
            "revenue_analysis": FPNA_REVENUE_ANALYSIS,
            "cogs_analysis": FPNA_COGS_ANALYSIS,
            "opex_analysis": FPNA_OPEX_ANALYSIS,
        })
        assert result["kpi_definitions"]["total_revenue"] == 260000
        assert result["kpi_definitions"]["gross_margin_pct"] == 76.2

    def test_calculates_variances_with_budget(self):
        result = fpna_analyst_role({
            "raw_data": {"budget_data": {"budgeted_revenue": 300000, "budgeted_cogs": 70000, "budgeted_opex": 60000}},
            "revenue_analysis": FPNA_REVENUE_ANALYSIS,
            "cogs_analysis": FPNA_COGS_ANALYSIS,
            "opex_analysis": FPNA_OPEX_ANALYSIS,
        })
        assert "Revenue" in result["variances"]
        assert "COGS" in result["variances"]
        assert "OpEx" in result["variances"]

    def test_generates_forecast(self):
        result = fpna_analyst_role({
            "raw_data": {},
            "revenue_analysis": FPNA_REVENUE_ANALYSIS,
            "cogs_analysis": FPNA_COGS_ANALYSIS,
            "opex_analysis": FPNA_OPEX_ANALYSIS,
        })
        assert result["forecast"]["revenue"] > 260000

    def test_has_kpi_dashboard(self):
        result = fpna_analyst_role({
            "raw_data": {},
            "revenue_analysis": FPNA_REVENUE_ANALYSIS,
            "cogs_analysis": FPNA_COGS_ANALYSIS,
            "opex_analysis": FPNA_OPEX_ANALYSIS,
        })
        assert len(result["kpi_breakdown"]) >= 4

    def test_flags_on_variance(self):
        result = fpna_analyst_role({
            "raw_data": {"budget_data": {"budgeted_revenue": 300000}},
            "revenue_analysis": {"total_revenue": 200000, "revenue_by_product": {}, "growth_rates": {}},
            "cogs_analysis": {"total_cogs": 0, "gross_profit": 0, "gross_margin_pct": 0},
            "opex_analysis": {"total_opex": 0, "operating_income": 0, "operating_margin": 0},
        })
        assert len(result["flags"]) >= 1

    def test_no_budget_no_variance(self):
        result = fpna_analyst_role({
            "raw_data": {},
            "revenue_analysis": FPNA_REVENUE_ANALYSIS,
            "cogs_analysis": FPNA_COGS_ANALYSIS,
            "opex_analysis": FPNA_OPEX_ANALYSIS,
        })
        assert len(result["variances"]) == 0

    def test_generates_report(self):
        result = fpna_analyst_role({
            "raw_data": {},
            "revenue_analysis": FPNA_REVENUE_ANALYSIS,
            "cogs_analysis": FPNA_COGS_ANALYSIS,
            "opex_analysis": FPNA_OPEX_ANALYSIS,
            "shared_context": {"company_name": "Test", "current_period": "Q1"},
        })
        assert "report" in result
        assert "# FP&A Analysis Report" in result["report"]

    def test_generates_handoff(self):
        result = fpna_analyst_role({
            "raw_data": {},
            "revenue_analysis": FPNA_REVENUE_ANALYSIS,
            "cogs_analysis": FPNA_COGS_ANALYSIS,
            "opex_analysis": FPNA_OPEX_ANALYSIS,
        })
        assert "handoff" in result
        assert "Report Generator" in result["handoff"]

    def test_role_label(self):
        result = fpna_analyst_role({
            "raw_data": {},
            "revenue_analysis": FPNA_REVENUE_ANALYSIS,
            "cogs_analysis": FPNA_COGS_ANALYSIS,
            "opex_analysis": FPNA_OPEX_ANALYSIS,
        })
        assert result["role"] == "FP&A Analyst"
