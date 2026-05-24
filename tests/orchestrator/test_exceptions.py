import pytest

from src.orchestrator.core.exceptions import (
    CompensationError,
    NexusConnectionError,
    OrchestratorException,
    StepExecutionError,
    WorkflowValidationError,
)


class TestOrchestratorException:
    def test_is_base_exception(self):
        assert issubclass(OrchestratorException, Exception)


class TestStepExecutionError:
    def test_stores_step_id(self):
        err = StepExecutionError("step-1", "something broke")
        assert err.step_id == "step-1"

    def test_includes_step_id_in_message(self):
        err = StepExecutionError("step-1", "something broke")
        assert "[step-1]" in str(err)

    def test_stores_cause_when_provided(self):
        cause = ValueError("original")
        err = StepExecutionError("step-1", "wrapped", cause=cause)
        assert err.cause is cause

    def test_is_subtype(self):
        assert issubclass(StepExecutionError, OrchestratorException)


class TestCompensationError:
    def test_stores_step_id(self):
        err = CompensationError("step-2", "rollback failed")
        assert err.step_id == "step-2"

    def test_includes_step_id_in_message(self):
        err = CompensationError("step-2", "rollback failed")
        assert "[step-2]" in str(err)
        assert "compensation" in str(err)

    def test_stores_cause_when_provided(self):
        cause = RuntimeError("db down")
        err = CompensationError("step-2", "rollback failed", cause=cause)
        assert err.cause is cause

    def test_is_subtype(self):
        assert issubclass(CompensationError, OrchestratorException)


class TestWorkflowValidationError:
    def test_is_subtype(self):
        assert issubclass(WorkflowValidationError, OrchestratorException)

    def test_accepts_message(self):
        err = WorkflowValidationError("no steps")
        assert "no steps" in str(err)


class TestNexusConnectionError:
    def test_is_subtype(self):
        assert issubclass(NexusConnectionError, OrchestratorException)

    def test_accepts_message(self):
        err = NexusConnectionError("PHP not found")
        assert "PHP not found" in str(err)
