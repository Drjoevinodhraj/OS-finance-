from __future__ import annotations

from typing import Any

import pytest

from src.orchestrator.core.context import SagaContext
from src.orchestrator.core.step import PythonStep, Step
from src.orchestrator.core.workflow import Workflow


@pytest.fixture()
def simple_workflow() -> Workflow:
    wf = Workflow(name="test-workflow")
    wf.add_steps(
        PythonStep("step-1", "First step", fn=lambda d: {"value": d.get("x", 0) * 2}),
        PythonStep(
            "step-2",
            "Second step",
            fn=lambda d: {
                "result": d.get("step_results", {})
                .get("step-1", {})
                .get("value", 0)
                + 1
            },
        ),
    )
    return wf


@pytest.fixture()
def empty_workflow() -> Workflow:
    return Workflow(name="empty")


@pytest.fixture()
def sample_context() -> SagaContext:
    return SagaContext(
        workflow_id="WF-test-20260523-abc123",
        workflow_name="test",
        tenant_id="acme",
        data={"x": 5, "ticker": "AAPL"},
    )


@pytest.fixture()
def tracking_compensation_workflow() -> tuple[Workflow, list[str]]:
    compensated: list[str] = []

    wf = Workflow(name="compensation-test")
    wf.add_steps(
        PythonStep(
            "step-ok",
            "Always succeeds",
            fn=lambda d: {"status": "ok"},
            compensate_fn=lambda d: compensated.append("step-ok"),
        ),
        PythonStep(
            "step-fail",
            "Always fails",
            fn=lambda d: (_ for _ in ()).throw(Exception("intentional failure")),
        ),
    )
    return wf, compensated


class DummyConnector:
    executed_ops: list[str] = []
    compensated_ops: list[str] = []

    @classmethod
    async def execute(cls, operation: str, params: dict, context: Any = None) -> dict[str, Any]:
        cls.executed_ops.append(operation)
        return {"operation": operation, "status": "ok", "run_id": f"NX-{operation}"}

    @classmethod
    async def compensate(cls, operation: str, context: Any = None) -> None:
        cls.compensated_ops.append(operation)

    @classmethod
    def reset(cls) -> None:
        cls.executed_ops.clear()
        cls.compensated_ops.clear()
