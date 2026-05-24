from __future__ import annotations

import asyncio

import pytest

from src.orchestrator.core.state import WorkflowState
from src.orchestrator.core.step import PythonStep
from src.orchestrator.core.workflow import Workflow
from src.orchestrator.core.exceptions import WorkflowValidationError


class TestWorkflowCreation:
    def test_default_id_contains_name(self):
        wf = Workflow(name="my-flow")
        assert "my-flow" in wf.id

    def test_default_id_contains_date(self):
        from datetime import datetime

        wf = Workflow(name="test")
        today = datetime.utcnow().strftime("%Y%m%d")
        assert today in wf.id

    def test_custom_workflow_id(self):
        wf = Workflow(workflow_id="custom-id", name="test")
        assert wf.id == "custom-id"

    def test_steps_starts_empty(self):
        wf = Workflow(name="test")
        assert wf.steps == []

    def test_add_step_returns_self_for_chaining(self):
        wf = Workflow(name="test")
        step = PythonStep("s1", "desc", fn=lambda d: {})
        returned = wf.add_step(step)
        assert returned is wf

    def test_add_steps_adds_multiple(self):
        wf = Workflow(name="test")
        s1 = PythonStep("s1", "d", fn=lambda d: {})
        s2 = PythonStep("s2", "d", fn=lambda d: {})
        wf.add_steps(s1, s2)
        assert len(wf.steps) == 2

    def test_add_steps_chaining(self):
        wf = Workflow(name="test")
        s1 = PythonStep("s1", "d", fn=lambda d: {})
        s2 = PythonStep("s2", "d", fn=lambda d: {})
        wf.add_steps(s1, s2)
        assert [s.id for s in wf.steps] == ["s1", "s2"]


class TestWorkflowValidation:
    def test_raises_on_empty_workflow(self):
        wf = Workflow(name="empty")
        with pytest.raises(WorkflowValidationError, match="no steps"):
            wf.validate()

    def test_raises_on_duplicate_step_ids(self):
        wf = Workflow(name="dup")
        wf.add_steps(
            PythonStep("same", "d", fn=lambda d: {}),
            PythonStep("same", "d", fn=lambda d: {}),
        )
        with pytest.raises(WorkflowValidationError, match="Duplicate"):
            wf.validate()

    def test_validates_ok_with_unique_steps(self, simple_workflow):
        simple_workflow.validate()


class TestWorkflowExecution:
    def test_runs_all_steps(self, simple_workflow):
        result = asyncio.run(simple_workflow.run({"x": 5}))
        assert result.success is True
        assert result.context.state == WorkflowState.COMPLETED

    def test_passes_data_between_steps(self, simple_workflow):
        result = asyncio.run(simple_workflow.run({"x": 5}))
        ctx = result.context
        step2_output = ctx.get_step_result("step-2")
        assert step2_output is not None
        assert step2_output["result"] == 11

    def test_records_step_results(self, simple_workflow):
        result = asyncio.run(simple_workflow.run({"x": 3}))
        ctx = result.context
        assert "step-1" in ctx.step_results
        assert "step-2" in ctx.step_results

    def test_records_step_execution_order(self, simple_workflow):
        result = asyncio.run(simple_workflow.run({"x": 1}))
        ctx = result.context
        step_ids = [r.step_id for r in ctx.step_records]
        assert step_ids == ["step-1", "step-2"]

    def test_sets_data_step_results_in_context(self, simple_workflow):
        result = asyncio.run(simple_workflow.run({"x": 7}))
        ctx = result.context
        assert "step_results" in ctx.data
        assert "step-1" in ctx.data["step_results"]

    def test_generates_workflow_id(self, simple_workflow):
        result = asyncio.run(simple_workflow.run({}))
        assert result.context.workflow_id.startswith("WF-")


class TestWorkflowCompensation:
    def test_compensates_on_step_failure(self, tracking_compensation_workflow):
        wf, compensated = tracking_compensation_workflow
        result = asyncio.run(wf.run({"x": 1}))
        assert result.context.state == WorkflowState.COMPENSATED
        assert result.success is False

    def test_calls_compensate_on_successful_steps(self, tracking_compensation_workflow):
        wf, compensated = tracking_compensation_workflow
        asyncio.run(wf.run({"x": 1}))
        assert "step-ok" in compensated
        assert "step-fail" not in compensated

    def test_compensates_in_reverse_order(self):
        order: list[str] = []
        wf = Workflow(name="order-test")
        wf.add_steps(
            PythonStep(
                "s1",
                "first",
                fn=lambda d: {},
                compensate_fn=lambda d: order.append("s1"),
            ),
            PythonStep(
                "s2",
                "second",
                fn=lambda d: {},
                compensate_fn=lambda d: order.append("s2"),
            ),
            PythonStep(
                "s3",
                "failing",
                fn=lambda d: (_ for _ in ()).throw(Exception("fail")),
            ),
        )
        asyncio.run(wf.run({}))
        assert order == ["s2", "s1"], f"Expected reverse order, got {order}"

    def test_no_compensation_when_first_step_fails(self):
        wf = Workflow(name="first-fail")
        wf.add_steps(
            PythonStep(
                "fail",
                "fails first",
                fn=lambda d: (_ for _ in ()).throw(Exception("fail")),
            ),
            PythonStep("s2", "never reached", fn=lambda d: {"ok": True}),
        )
        result = asyncio.run(wf.run({}))
        assert result.context.state == WorkflowState.COMPENSATED
        assert result.context.step_records[0].status == "failed"


class TestWorkflowMultipleRuns:
    def test_can_run_twice_with_different_data(self, simple_workflow):
        r1 = asyncio.run(simple_workflow.run({"x": 2}))
        r2 = asyncio.run(simple_workflow.run({"x": 10}))
        assert r1.context.get_step_result("step-2")["result"] == 5
        assert r2.context.get_step_result("step-2")["result"] == 21


class TestWorkflowEdgeCases:
    def test_run_with_no_data(self):
        wf = Workflow(name="no-data")
        wf.add_steps(PythonStep("s1", "d", fn=lambda d: {"ran": True}))
        result = asyncio.run(wf.run())
        assert result.success is True
        assert "step_results" in result.context.data

    def test_run_with_none_data(self):
        wf = Workflow(name="none-data")
        wf.add_steps(PythonStep("s1", "d", fn=lambda d: {"ran": True}))
        result = asyncio.run(wf.run(None))
        assert result.success is True

    def test_single_step_workflow(self):
        wf = Workflow(name="single")
        wf.add_steps(PythonStep("only", "only step", fn=lambda d: {"val": 1}))
        result = asyncio.run(wf.run({}))
        assert result.success is True
        assert len(result.context.step_records) == 1

    def test_many_steps(self):
        wf = Workflow(name="many")
        wf.add_steps(
            *[
                PythonStep(f"s{i}", f"step {i}", fn=lambda d, i=i: {"idx": i})
                for i in range(10)
            ]
        )
        result = asyncio.run(wf.run({}))
        assert result.success is True
        assert len(result.context.step_records) == 10

    def test_tenant_id_is_carried_to_context(self):
        wf = Workflow(name="tenant-test", tenant_id="my-org")
        wf.add_steps(PythonStep("s1", "d", fn=lambda d: {}))
        result = asyncio.run(wf.run({}))
        assert result.context.tenant_id == "my-org"

    def test_tenant_id_defaults_to_none(self):
        wf = Workflow(name="no-tenant")
        wf.add_steps(PythonStep("s1", "d", fn=lambda d: {}))
        result = asyncio.run(wf.run({}))
        assert result.context.tenant_id is None
