from src.orchestrator.core.context import SagaContext, StepRecord, WorkflowResult
from src.orchestrator.core.state import WorkflowState


class TestSagaContext:
    def test_default_state_is_initiated(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        assert ctx.state == WorkflowState.INITIATED

    def test_has_workflow_id(self):
        ctx = SagaContext(workflow_id="WF-abc", workflow_name="test")
        assert ctx.workflow_id == "WF-abc"

    def test_stores_tenant_id(self):
        ctx = SagaContext(
            workflow_id="WF-1", workflow_name="test", tenant_id="acme"
        )
        assert ctx.tenant_id == "acme"

    def test_data_defaults_to_empty_dict(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        assert ctx.data == {}

    def test_get_returns_default_for_missing_key(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        assert ctx.get("nonexistent", "fallback") == "fallback"

    def test_set_and_get_data(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        ctx.set("ticker", "AAPL")
        assert ctx.get("ticker") == "AAPL"

    def test_add_step_result_and_retrieve(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        ctx.add_step_result("step-1", {"value": 42})
        assert ctx.get_step_result("step-1") == {"value": 42}

    def test_get_step_result_returns_none_for_unknown(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        assert ctx.get_step_result("ghost") is None

    def test_step_records_starts_empty(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        assert ctx.step_records == []

    def test_step_records_appends(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        record = StepRecord(
            step_id="s1", description="first", status="completed"
        )
        ctx.step_records.append(record)
        assert len(ctx.step_records) == 1
        assert ctx.step_records[0].step_id == "s1"

    def test_has_started_at_timestamp(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        assert ctx.started_at is not None

    def test_completed_at_defaults_none(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        assert ctx.completed_at is None

    def test_to_dict_contains_key_fields(self):
        ctx = SagaContext(workflow_id="WF-x", workflow_name="test")
        d = ctx.to_dict()
        assert d["workflow_id"] == "WF-x"
        assert d["workflow_name"] == "test"
        assert d["state"] == "initiated"
        assert "step_records" in d
        assert "step_results" in d

    def test_to_dict_includes_step_records(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        ctx.step_records.append(
            StepRecord(
                step_id="s1",
                description="first",
                status="completed",
                output={"key": "val"},
            )
        )
        d = ctx.to_dict()
        assert len(d["step_records"]) == 1
        assert d["step_records"][0]["step_id"] == "s1"
        assert d["step_records"][0]["status"] == "completed"

    def test_metadata_defaults_empty(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        assert ctx.metadata == {}

    def test_metadata_custom(self):
        ctx = SagaContext(
            workflow_id="WF-1",
            workflow_name="test",
            metadata={"env": "staging", "version": 2},
        )
        assert ctx.metadata["env"] == "staging"


class TestWorkflowResult:
    def test_completed_sets_state_to_completed(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        result = WorkflowResult.completed(ctx)
        assert ctx.state == WorkflowState.COMPLETED
        assert result.success is True

    def test_completed_sets_completed_at(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        result = WorkflowResult.completed(ctx)
        assert ctx.completed_at is not None
        assert result.message == "Workflow completed"

    def test_failed_sets_state_to_failed(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        result = WorkflowResult.failed(ctx, error="timeout")
        assert ctx.state == WorkflowState.FAILED
        assert result.success is False
        assert ctx.error == "timeout"

    def test_failed_sets_completed_at(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        WorkflowResult.failed(ctx, error="err")
        assert ctx.completed_at is not None

    def test_compensated_sets_state_to_compensated(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        result = WorkflowResult.compensated(ctx, error="failed at step-2")
        assert ctx.state == WorkflowState.COMPENSATED
        assert result.success is False
        assert ctx.error == "failed at step-2"

    def test_compensated_message(self):
        ctx = SagaContext(workflow_id="WF-1", workflow_name="test")
        result = WorkflowResult.compensated(ctx, error="fail")
        assert "compensated" in result.message


class TestStepRecord:
    def test_default_output_is_none(self):
        r = StepRecord(step_id="s1", description="d", status="pending")
        assert r.output is None

    def test_default_error_is_none(self):
        r = StepRecord(step_id="s1", description="d", status="pending")
        assert r.error is None

    def test_default_started_at_is_none(self):
        r = StepRecord(step_id="s1", description="d", status="pending")
        assert r.started_at is None

    def test_can_set_output(self):
        r = StepRecord(
            step_id="s1",
            description="d",
            status="completed",
            output={"key": "val"},
        )
        assert r.output == {"key": "val"}

    def test_can_set_error(self):
        r = StepRecord(
            step_id="s1",
            description="d",
            status="failed",
            error="something broke",
        )
        assert r.error == "something broke"
