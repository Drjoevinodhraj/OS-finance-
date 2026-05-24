from src.orchestrator.core.state import StepStatus, WorkflowState


class TestWorkflowState:
    def test_has_initiated_state(self):
        assert WorkflowState.INITIATED == "initiated"

    def test_has_running_state(self):
        assert WorkflowState.RUNNING == "running"

    def test_has_completed_state(self):
        assert WorkflowState.COMPLETED == "completed"

    def test_has_failed_state(self):
        assert WorkflowState.FAILED == "failed"

    def test_has_compensating_state(self):
        assert WorkflowState.COMPENSATING == "compensating"

    def test_has_compensated_state(self):
        assert WorkflowState.COMPENSATED == "compensated"

    def test_has_validating_state(self):
        assert WorkflowState.VALIDATING == "validating"

    def test_all_states_are_unique(self):
        values = [s.value for s in WorkflowState]
        assert len(values) == len(set(values))


class TestStepStatus:
    def test_has_pending_status(self):
        assert StepStatus.PENDING == "pending"

    def test_has_running_status(self):
        assert StepStatus.RUNNING == "running"

    def test_has_completed_status(self):
        assert StepStatus.COMPLETED == "completed"

    def test_has_failed_status(self):
        assert StepStatus.FAILED == "failed"

    def test_has_compensated_status(self):
        assert StepStatus.COMPENSATED == "compensated"

    def test_all_statuses_are_unique(self):
        values = [s.value for s in StepStatus]
        assert len(values) == len(set(values))
