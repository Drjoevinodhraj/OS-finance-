from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.orchestrator.core.state import WorkflowState


@dataclass
class StepRecord:
    step_id: str
    description: str
    status: str
    output: dict[str, Any] | None = None
    error: str | None = None
    started_at: str | None = None
    completed_at: str | None = None


@dataclass
class CheckpointResult:
    gate: str
    passed: bool
    checks: dict[str, bool]
    failures: list[str] = field(default_factory=list)
    message: str = ""


@dataclass
class EscalationRecord:
    level: str
    step_id: str
    reason: str
    details: dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    resolved: bool = False


@dataclass
class SagaContext:
    workflow_id: str
    workflow_name: str
    tenant_id: str | None = None
    data: dict[str, Any] = field(default_factory=dict)
    step_results: dict[str, Any] = field(default_factory=dict)
    step_records: list[StepRecord] = field(default_factory=list)
    state: WorkflowState = WorkflowState.INITIATED
    error: str | None = None
    started_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    completed_at: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    checkpoints: list[CheckpointResult] = field(default_factory=list)
    escalations: list[EscalationRecord] = field(default_factory=list)
    execution_mode: str = "full"
    skipped_steps: list[str] = field(default_factory=list)

    def add_step_result(self, step_id: str, result: Any) -> None:
        self.step_results[step_id] = result

    def get_step_result(self, step_id: str) -> Any:
        return self.step_results.get(step_id)

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.data[key] = value

    def add_checkpoint(self, gate: str, passed: bool, checks: dict[str, bool], message: str = "") -> CheckpointResult:
        failures = [k for k, v in checks.items() if not v]
        result = CheckpointResult(
            gate=gate,
            passed=passed,
            checks=checks,
            failures=failures,
            message=message,
        )
        self.checkpoints.append(result)
        return result

    def add_escalation(self, level: str, step_id: str, reason: str, details: dict | None = None) -> EscalationRecord:
        record = EscalationRecord(
            level=level,
            step_id=step_id,
            reason=reason,
            details=details or {},
        )
        self.escalations.append(record)
        return record

    @property
    def duration_seconds(self) -> float | None:
        if not self.completed_at:
            return None
        start = datetime.fromisoformat(self.started_at)
        end = datetime.fromisoformat(self.completed_at)
        return (end - start).total_seconds()

    def generate_log(self) -> str:
        lines = [
            "# Workflow Execution Log",
            "",
            f"**Workflow ID:** {self.workflow_id}",
            f"**Name:** {self.workflow_name}",
            f"**Mode:** {self.execution_mode}",
            f"**Started:** {self.started_at}",
            f"**Completed:** {self.completed_at or 'N/A'}",
            f"**Duration:** {self._fmt_duration()}",
            f"**State:** {self.state.value}",
            f"**Error:** {self.error or 'None'}",
            "",
            "## Steps",
        ]
        for r in self.step_records:
            dur = ""
            if r.started_at and r.completed_at:
                s = datetime.fromisoformat(r.started_at)
                e = datetime.fromisoformat(r.completed_at)
                dur = f" ({self._fmt_delta(e - s)})"
            status_icon = {
                "completed": "✓", "failed": "✗", "skipped": "–",
                "running": "…", "compensated": "↩",
            }.get(r.status, "?")
            lines.append(f"- **{r.step_id}**: {status_icon} {r.status}{dur}")
            if r.error:
                lines.append(f"  - Error: {r.error}")

        if self.checkpoints:
            lines.extend(["", "## Quality Gates"])
            for cp in self.checkpoints:
                icon = "✓" if cp.passed else "✗"
                lines.append(f"- {icon} {cp.gate}: {cp.message or ('Passed' if cp.passed else 'Failed')}")
                if cp.failures:
                    for f in cp.failures:
                        lines.append(f"  - Missing: {f}")

        if self.escalations:
            lines.extend(["", "## Escalations"])
            for esc in self.escalations:
                icon = "⚠️" if esc.level == "warning" else "🚨"
                lines.append(f"- {icon} [{esc.level}] {esc.step_id}: {esc.reason}")
                if esc.details:
                    for k, v in esc.details.items():
                        lines.append(f"  - {k}: {v}")

        if self.metadata:
            lines.extend(["", "## Metadata"])
            for k, v in self.metadata.items():
                lines.append(f"- **{k}:** {v}")

        lines.extend(["", "---", f"_Generated: {datetime.utcnow().isoformat()}_"])
        return "\n".join(lines)

    def _fmt_duration(self) -> str:
        if not self.completed_at:
            return "in progress"
        dur = self.duration_seconds
        if dur is None:
            return "N/A"
        return self._fmt_seconds(dur)

    @staticmethod
    def _fmt_seconds(seconds: float) -> str:
        if seconds < 60:
            return f"{seconds:.0f}s"
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        if minutes < 60:
            return f"{minutes}m {secs}s"
        hours = minutes // 60
        minutes = minutes % 60
        return f"{hours}h {minutes}m {secs}s"

    @staticmethod
    def _fmt_delta(delta) -> str:
        total = delta.total_seconds()
        if total < 60:
            return f"{total:.0f}s"
        minutes = int(total // 60)
        secs = int(total % 60)
        if minutes < 60:
            return f"{minutes}m {secs}s"
        hours = minutes // 60
        minutes = minutes % 60
        return f"{hours}h {minutes}m {secs}s"

    def to_dict(self) -> dict[str, Any]:
        return {
            "workflow_id": self.workflow_id,
            "workflow_name": self.workflow_name,
            "tenant_id": self.tenant_id,
            "state": self.state.value,
            "error": self.error,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "duration_seconds": self.duration_seconds,
            "execution_mode": self.execution_mode,
            "skipped_steps": list(self.skipped_steps),
            "step_records": [
                {
                    "step_id": r.step_id,
                    "description": r.description,
                    "status": r.status,
                    "error": r.error,
                    "started_at": r.started_at,
                    "completed_at": r.completed_at,
                }
                for r in self.step_records
            ],
            "step_results": {
                k: v for k, v in self.step_results.items() if v is not None
            },
            "checkpoints": [
                {"gate": c.gate, "passed": c.passed, "checks": c.checks, "failures": c.failures, "message": c.message}
                for c in self.checkpoints
            ],
            "escalations": [
                {"level": e.level, "step_id": e.step_id, "reason": e.reason, "details": e.details, "timestamp": e.timestamp}
                for e in self.escalations
            ],
            "metadata": self.metadata,
        }


@dataclass
class WorkflowResult:
    success: bool
    context: SagaContext
    message: str = ""

    @classmethod
    def completed(cls, context: SagaContext) -> WorkflowResult:
        context.state = WorkflowState.COMPLETED
        context.completed_at = datetime.utcnow().isoformat()
        return cls(success=True, context=context, message="Workflow completed")

    @classmethod
    def failed(cls, context: SagaContext, error: str = "") -> WorkflowResult:
        context.state = WorkflowState.FAILED
        context.error = error
        context.completed_at = datetime.utcnow().isoformat()
        return cls(success=False, context=context, message=f"Workflow failed: {error}")

    @classmethod
    def compensated(cls, context: SagaContext, error: str = "") -> WorkflowResult:
        context.state = WorkflowState.COMPENSATED
        context.error = error
        context.completed_at = datetime.utcnow().isoformat()
        return cls(
            success=False,
            context=context,
            message=f"Workflow compensated after failure: {error}",
        )

    @classmethod
    def paused(cls, context: SagaContext, error: str = "") -> WorkflowResult:
        context.state = WorkflowState.PAUSED
        context.error = error
        return cls(success=False, context=context, message=f"Workflow paused: {error}")

    @classmethod
    def halted(cls, context: SagaContext, error: str = "") -> WorkflowResult:
        context.state = WorkflowState.HALTED
        context.error = error
        context.completed_at = datetime.utcnow().isoformat()
        return cls(success=False, context=context, message=f"Workflow halted: {error}")
