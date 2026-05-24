from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from src.orchestrator.core.context import SagaContext, StepRecord, WorkflowResult
from src.orchestrator.core.exceptions import (
    CheckpointFailed,
    StepExecutionError,
    WorkflowHalted,
    WorkflowPaused,
    WorkflowValidationError,
)
from src.orchestrator.core.state import StepStatus, WorkflowState
from src.orchestrator.core.step import Step


class Workflow:
    def __init__(
        self,
        workflow_id: str | None = None,
        name: str = "",
        tenant_id: str | None = None,
    ):
        self.id = workflow_id or _generate_workflow_id(name)
        self.name = name
        self._tenant_id = tenant_id
        self._steps: list[Step] = []

    def add_step(self, step: Step) -> Workflow:
        self._steps.append(step)
        return self

    def add_steps(self, *steps: Step) -> Workflow:
        self._steps.extend(steps)
        return self

    @property
    def steps(self) -> list[Step]:
        return list(self._steps)

    def validate(self) -> None:
        if not self._steps:
            raise WorkflowValidationError(f"Workflow '{self.name}' has no steps")
        seen = set()
        for step in self._steps:
            if step.id in seen:
                raise WorkflowValidationError(f"Duplicate step id '{step.id}'")
            seen.add(step.id)

    async def run(
        self,
        initial_data: dict[str, Any] | None = None,
        *,
        mode: str = "full",
        skip_steps: list[str] | None = None,
    ) -> WorkflowResult:
        self.validate()
        context = SagaContext(
            workflow_id=self.id,
            workflow_name=self.name,
            tenant_id=self._tenant_id,
            data=initial_data or {},
            state=WorkflowState.RUNNING,
            execution_mode=mode,
            skipped_steps=skip_steps or [],
        )

        skip_list = skip_steps or []

        for step in self._steps:
            if step.id in skip_list:
                step.status = StepStatus.SKIPPED
                context.step_records.append(StepRecord(
                    step_id=step.id,
                    description=step.description,
                    status=StepStatus.SKIPPED.value,
                ))
                continue

            if context.state == WorkflowState.PAUSED:
                return WorkflowResult.paused(
                    context,
                    error=f"Workflow paused before step '{step.id}' — awaiting user input",
                )
            if context.state == WorkflowState.HALTED:
                return WorkflowResult.halted(
                    context,
                    error=f"Workflow halted before step '{step.id}'",
                )

            try:
                result = await step.run(context)
                context.add_step_result(step.id, result)
                context.data["step_results"] = dict(context.step_results)

                # Run checkpoint after step if one is registered
                if hasattr(step, "_checkpoint_fn") and step._checkpoint_fn:
                    cp_passed, cp_msg, cp_checks = step._checkpoint_fn(context)
                    context.add_checkpoint(
                        gate=f"checkpoint-{step.id}",
                        passed=cp_passed,
                        checks=cp_checks,
                        message=cp_msg,
                    )
                    if not cp_passed:
                        raise CheckpointFailed(
                            step.id,
                            cp_msg,
                            check_results=cp_checks,
                        )

            except StepExecutionError as e:
                if getattr(e, "_escalation_level", None) == "pause":
                    context.state = WorkflowState.PAUSED
                    context.add_escalation("warning", step.id, str(e))
                    return WorkflowResult.paused(context, error=str(e))
                if getattr(e, "_escalation_level", None) == "halt":
                    context.state = WorkflowState.HALTED
                    context.add_escalation("critical", step.id, str(e))
                    return WorkflowResult.halted(context, error=str(e))
                await self._compensate_reverse(context)
                return WorkflowResult.compensated(
                    context, error=f"Failed at step '{step.id}'"
                )
            except CheckpointFailed as e:
                context.add_escalation("critical", step.id, e.reason, details=e.check_results)
                await self._compensate_reverse(context)
                context.state = WorkflowState.FAILED
                return WorkflowResult.failed(context, error=str(e))
            except WorkflowPaused as e:
                context.state = WorkflowState.PAUSED
                context.add_escalation("warning", step.id, e.reason, details=e.details)
                return WorkflowResult.paused(context, error=str(e))
            except WorkflowHalted as e:
                context.state = WorkflowState.HALTED
                context.add_escalation("critical", step.id, e.reason, details=e.details)
                return WorkflowResult.halted(context, error=str(e))
            except Exception as e:
                await self._compensate_reverse(context)
                return WorkflowResult.compensated(
                    context, error=f"Unexpected error at step '{step.id}': {e}"
                )

        return WorkflowResult.completed(context)

    async def compensate(self) -> None:
        for step in reversed(self._steps):
            if step.status == StepStatus.COMPLETED:
                await step.run_compensate(SagaContext(
                    workflow_id=self.id, workflow_name=self.name,
                ))

    async def _compensate_reverse(self, context: SagaContext) -> None:
        for step in reversed(self._steps):
            if step.status == StepStatus.COMPLETED:
                await step.run_compensate(context)

    def get_step_ids(self) -> list[str]:
        return [s.id for s in self._steps]


def _generate_workflow_id(name: str) -> str:
    date_part = datetime.utcnow().strftime("%Y%m%d")
    short_id = uuid.uuid4().hex[:8]
    safe_name = name.replace(" ", "-").lower() if name else "workflow"
    return f"WF-{safe_name}-{date_part}-{short_id}"
