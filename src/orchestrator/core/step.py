from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Callable, Coroutine, Optional, Union

from src.orchestrator.core.context import SagaContext, StepRecord
from src.orchestrator.core.exceptions import CompensationError, StepExecutionError
from src.orchestrator.core.state import StepStatus


class Step(ABC):
    def __init__(self, step_id: str, description: str = ""):
        self.id = step_id
        self.description = description or step_id
        self.status = StepStatus.PENDING
        self._checkpoint_fn: Callable[[SagaContext], tuple[bool, str, dict[str, bool]]] | None = None

    def set_checkpoint(
        self,
        fn: Callable[[SagaContext], tuple[bool, str, dict[str, bool]]],
    ) -> Step:
        self._checkpoint_fn = fn
        return self

    @abstractmethod
    async def execute(self, context: SagaContext) -> dict[str, Any]:
        ...

    async def compensate(self, context: SagaContext) -> None:
        pass

    async def run(self, context: SagaContext) -> dict[str, Any]:
        self.status = StepStatus.RUNNING
        record = StepRecord(
            step_id=self.id,
            description=self.description,
            status=StepStatus.RUNNING.value,
            started_at=datetime.utcnow().isoformat(),
        )
        context.step_records.append(record)
        try:
            result = await self.execute(context)
            self.status = StepStatus.COMPLETED
            record.status = StepStatus.COMPLETED.value
            record.completed_at = datetime.utcnow().isoformat()
            record.output = result
            return result
        except Exception as e:
            self.status = StepStatus.FAILED
            record.status = StepStatus.FAILED.value
            record.error = str(e)
            record.completed_at = datetime.utcnow().isoformat()
            raise StepExecutionError(self.id, str(e), cause=e)

    async def run_compensate(self, context: SagaContext) -> None:
        try:
            await self.compensate(context)
            self.status = StepStatus.COMPENSATED
        except Exception as e:
            raise CompensationError(self.id, str(e), cause=e)


Fn = Union[
    Callable[[dict[str, Any]], Coroutine[Any, Any, dict[str, Any]]],
    Callable[[dict[str, Any]], dict[str, Any]],
]


class AgentStep(Step):
    def __init__(
        self,
        step_id: str,
        description: str,
        agent_fn: Fn,
        input_mapper: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    ):
        super().__init__(step_id, description)
        self.agent_fn = agent_fn
        self.input_mapper = input_mapper or (lambda data: data)

    async def execute(self, context: SagaContext) -> dict[str, Any]:
        step_input = self.input_mapper(context.data)
        result = self.agent_fn(step_input)
        if asyncio.iscoroutine(result):
            result = await result
        return result if isinstance(result, dict) else {"output": result}


class FinanceStep(Step):
    def __init__(
        self,
        step_id: str,
        description: str,
        operation: str,
        params_fn: Callable[[dict[str, Any]], dict[str, Any]],
        connector: Any = None,
    ):
        super().__init__(step_id, description)
        self.operation = operation
        self.params_fn = params_fn
        self._connector = connector

    @property
    def _nexus(self):
        if self._connector is None:
            from src.orchestrator.connectors.nexus import NexusConnector
            return NexusConnector
        return self._connector

    async def execute(self, context: SagaContext) -> dict[str, Any]:
        params = self.params_fn(context.data)
        result = await self._nexus.execute(self.operation, params, context)
        return {"operation": self.operation, "result": result}

    async def compensate(self, context: SagaContext) -> None:
        await self._nexus.compensate(self.operation, context)


class PythonStep(Step):
    def __init__(
        self,
        step_id: str,
        description: str,
        fn: Fn,
        compensate_fn: Fn | None = None,
    ):
        super().__init__(step_id, description)
        self.fn = fn
        self._compensate_fn = compensate_fn

    async def execute(self, context: SagaContext) -> dict[str, Any]:
        result = self.fn(context.data)
        if asyncio.iscoroutine(result):
            result = await result
        return result if isinstance(result, dict) else {"output": result}

    async def compensate(self, context: SagaContext) -> None:
        if self._compensate_fn:
            result = self._compensate_fn(context.data)
            if asyncio.iscoroutine(result):
                await result


class CompositeStep(Step):
    def __init__(self, step_id: str, description: str, sub_workflow: Any):
        from src.orchestrator.core.workflow import Workflow
        super().__init__(step_id, description)
        self.sub_workflow: Workflow = sub_workflow

    async def execute(self, context: SagaContext) -> dict[str, Any]:
        sub_context = await self.sub_workflow.run(context.data)
        return {
            "sub_workflow_id": self.sub_workflow.id,
            "sub_workflow_result": sub_context.to_dict() if hasattr(sub_context, "to_dict") else str(sub_context),
        }

    async def compensate(self, context: SagaContext) -> None:
        await self.sub_workflow.compensate()
