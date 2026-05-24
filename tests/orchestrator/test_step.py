from __future__ import annotations

import asyncio
from typing import Any

import pytest

from src.orchestrator.core.context import SagaContext
from src.orchestrator.core.exceptions import StepExecutionError
from src.orchestrator.core.state import StepStatus
from src.orchestrator.core.step import (
    AgentStep,
    CompositeStep,
    FinanceStep,
    PythonStep,
    Step,
)
from src.orchestrator.core.workflow import Workflow


class TestStepBase:
    def test_abstract_class_cannot_be_instantiated(self):
        with pytest.raises(TypeError):
            Step("step-1")  # type: ignore[abstract]

    def test_default_description_equals_step_id(self):
        class ConcreteStep(Step):
            async def execute(self, context: SagaContext) -> dict[str, Any]:
                return {}

        s = ConcreteStep("my-step")
        assert s.description == "my-step"

    def test_custom_description(self):
        class ConcreteStep(Step):
            async def execute(self, context: SagaContext) -> dict[str, Any]:
                return {}

        s = ConcreteStep("my-step", "Custom description")
        assert s.description == "Custom description"

    def test_default_status_is_pending(self):
        class ConcreteStep(Step):
            async def execute(self, context: SagaContext) -> dict[str, Any]:
                return {}

        s = ConcreteStep("s1")
        assert s.status == StepStatus.PENDING

    def test_compensate_is_noop_by_default(self):
        class ConcreteStep(Step):
            async def execute(self, context: SagaContext) -> dict[str, Any]:
                return {}

        s = ConcreteStep("s1")
        result = asyncio.run(s.compensate(SagaContext("WF-1", "test")))
        assert result is None


class TestPythonStep:
    def test_execute_runs_function(self):
        step = PythonStep("double", "Double", fn=lambda d: {"x": d.get("v", 0) * 2})
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test", data={"v": 5})
        result = asyncio.run(step.execute(ctx))
        assert result == {"x": 10}

    def test_execute_wraps_non_dict_result(self):
        step = PythonStep("fn", "test", fn=lambda d: 42)
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        result = asyncio.run(step.execute(ctx))
        assert result == {"output": 42}

    def test_execute_accepts_none_result(self):
        step = PythonStep("fn", "test", fn=lambda d: None)
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        result = asyncio.run(step.execute(ctx))
        assert result == {"output": None}

    def test_run_updates_status_to_completed(self):
        step = PythonStep("fn", "test", fn=lambda d: {"ok": True})
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        asyncio.run(step.run(ctx))
        assert step.status == StepStatus.COMPLETED

    def test_run_records_step_record(self):
        step = PythonStep("my-step", "desc", fn=lambda d: {"ok": True})
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        asyncio.run(step.run(ctx))
        assert len(ctx.step_records) == 1
        assert ctx.step_records[0].step_id == "my-step"
        assert ctx.step_records[0].status == "completed"

    def test_run_raises_on_failure(self):
        step = PythonStep(
            "bad", "fails", fn=lambda d: (_ for _ in ()).throw(ValueError("nope"))
        )
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        with pytest.raises(StepExecutionError) as exc:
            asyncio.run(step.run(ctx))
        assert exc.value.step_id == "bad"

    def test_run_sets_failed_status_on_error(self):
        step = PythonStep(
            "bad", "fails", fn=lambda d: (_ for _ in ()).throw(RuntimeError("boom"))
        )
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        with pytest.raises(StepExecutionError):
            asyncio.run(step.run(ctx))
        assert step.status == StepStatus.FAILED

    def test_compensate_calls_compensate_fn(self):
        traced: list[str] = []
        step = PythonStep(
            "fn",
            "test",
            fn=lambda d: {"ok": True},
            compensate_fn=lambda d: traced.append("compensated"),
        )
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        asyncio.run(step.run_compensate(ctx))
        assert "compensated" in traced

    def test_compensate_is_noop_when_no_compensate_fn(self):
        step = PythonStep("fn", "test", fn=lambda d: {"ok": True})
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        asyncio.run(step.run_compensate(ctx))
        assert step.status == StepStatus.COMPENSATED

    def test_execute_with_async_fn(self):
        async def async_fn(data: dict[str, Any]) -> dict[str, Any]:
            await asyncio.sleep(0.01)
            return {"result": data.get("x", 0) + 1}

        step = PythonStep("async", "async test", fn=async_fn)
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test", data={"x": 10})
        result = asyncio.run(step.execute(ctx))
        assert result == {"result": 11}


class TestAgentStep:
    def test_execute_runs_agent_fn(self):
        def agent(data: dict[str, Any]) -> dict[str, Any]:
            return {"signal": "bullish", "confidence": 0.8}

        step = AgentStep("sentiment", "Sentiment analysis", agent_fn=agent)
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        result = asyncio.run(step.execute(ctx))
        assert result["signal"] == "bullish"

    def test_input_mapper_transforms_data(self):
        def agent(data: dict[str, Any]) -> dict[str, Any]:
            return {"ticker": data.get("ticker"), "val": data.get("val")}

        step = AgentStep(
            "agent",
            "test",
            agent_fn=agent,
            input_mapper=lambda d: {"ticker": d.get("symbol"), "val": 99},
        )
        ctx = SagaContext(
            workflow_id="WF-1",
            workflow_name="test",
            data={"symbol": "AAPL", "price": 150},
        )
        result = asyncio.run(step.execute(ctx))
        assert result["ticker"] == "AAPL"
        assert result["val"] == 99

    def test_input_mapper_default_passes_all_data(self):
        def agent(data: dict[str, Any]) -> dict[str, Any]:
            return {"keys": sorted(data.keys())}

        step = AgentStep("agent", "test", agent_fn=agent)
        ctx = SagaContext(
            workflow_id="WF-1",
            workflow_name="test",
            data={"a": 1, "b": 2},
        )
        result = asyncio.run(step.execute(ctx))
        assert "a" in result["keys"]
        assert "b" in result["keys"]

    def test_wraps_non_dict_result(self):
        step = AgentStep("agent", "test", agent_fn=lambda d: "just a string")
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        result = asyncio.run(step.execute(ctx))
        assert result == {"output": "just a string"}


class TestFinanceStep:
    def test_execute_calls_connector(self, monkeypatch):
        from tests.orchestrator.conftest import DummyConnector

        DummyConnector.reset()
        step = FinanceStep(
            "post-gl",
            "Post to GL",
            operation="gl.post_depreciation",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "amount": data.get("amount"),
            },
            connector=DummyConnector,
        )
        ctx = SagaContext(
            workflow_id="WF-1",
            workflow_name="test",
            data={"tenant_id": "acme", "amount": 1000},
        )
        result = asyncio.run(step.execute(ctx))
        assert result["operation"] == "gl.post_depreciation"
        assert result["result"]["status"] == "ok"
        assert "gl.post_depreciation" in DummyConnector.executed_ops

    def test_execute_builds_params_from_data(self, monkeypatch):
        from tests.orchestrator.conftest import DummyConnector

        DummyConnector.reset()
        step = FinanceStep(
            "calc",
            "Calculate",
            operation="depreciation.calculate",
            params_fn=lambda data: {
                "asset_ids": data.get("assets"),
                "period": data.get("period"),
            },
            connector=DummyConnector,
        )
        ctx = SagaContext(
            workflow_id="WF-1",
            workflow_name="test",
            data={"assets": ["A1", "A2"], "period": "2026-05"},
        )
        result = asyncio.run(step.execute(ctx))
        assert result["result"]["status"] == "ok"

    def test_compensate_calls_connector_compensate(self, monkeypatch):
        from tests.orchestrator.conftest import DummyConnector

        DummyConnector.reset()
        step = FinanceStep(
            "post",
            "Post",
            operation="gl.post_depreciation",
            params_fn=lambda d: {},
            connector=DummyConnector,
        )
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        asyncio.run(step.run_compensate(ctx))
        assert "gl.post_depreciation" in DummyConnector.compensated_ops

    def test_raises_when_connector_not_configured(self):
        step = FinanceStep(
            "op",
            "test",
            operation="period.verify_open",
            params_fn=lambda d: {},
        )
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        with pytest.raises(Exception):
            asyncio.run(step.execute(ctx))


class TestCompositeStep:
    def test_execute_runs_sub_workflow(self):
        sub_wf = Workflow(name="sub")
        sub_wf.add_steps(
            PythonStep("inner", "Inner step", fn=lambda d: {"value": d.get("x", 0) + 1})
        )
        step = CompositeStep("composite", "Wraps sub-workflow", sub_workflow=sub_wf)
        ctx = SagaContext(
            workflow_id="WF-1", workflow_name="test", data={"x": 10}
        )
        result = asyncio.run(step.execute(ctx))
        assert "sub_workflow_id" in result

    def test_compensate_calls_sub_workflow_compensate(self):
        traced: list[str] = []
        sub_wf = Workflow(name="sub")
        sub_wf.add_steps(
            PythonStep(
                "inner",
                "Inner step",
                fn=lambda d: {"ok": True},
                compensate_fn=lambda d: traced.append("compensated"),
            )
        )
        step = CompositeStep("composite", "Wraps sub-workflow", sub_workflow=sub_wf)
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        asyncio.run(step.run(ctx))
        asyncio.run(step.compensate(ctx))
        assert "compensated" in traced
