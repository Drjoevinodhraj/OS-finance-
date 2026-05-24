from typing import Optional


class OrchestratorException(Exception):
    pass


class StepExecutionError(OrchestratorException):
    def __init__(self, step_id: str, message: str, cause: Optional[Exception] = None):
        self.step_id = step_id
        self.cause = cause
        super().__init__(f"[{step_id}] {message}")


class CompensationError(OrchestratorException):
    def __init__(self, step_id: str, message: str, cause: Optional[Exception] = None):
        self.step_id = step_id
        self.cause = cause
        super().__init__(f"[{step_id}] compensation failed: {message}")


class WorkflowValidationError(OrchestratorException):
    pass


class NexusConnectionError(OrchestratorException):
    pass


class WorkflowPaused(OrchestratorException):
    """Raised when the workflow pauses for user input (missing data, etc.)."""
    def __init__(self, step_id: str, reason: str, details: Optional[dict] = None):
        self.step_id = step_id
        self.reason = reason
        self.details = details or {}
        super().__init__(f"[{step_id}] PAUSED: {reason}")


class WorkflowHalted(OrchestratorException):
    """Raised when the workflow halts due to a critical failure (verification rejected, etc.)."""
    def __init__(self, step_id: str, reason: str, details: Optional[dict] = None):
        self.step_id = step_id
        self.reason = reason
        self.details = details or {}
        super().__init__(f"[{step_id}] HALTED: {reason}")


class CheckpointFailed(OrchestratorException):
    """Raised when a quality gate / checkpoint fails."""
    def __init__(self, step_id: str, reason: str, check_results: Optional[dict] = None):
        self.step_id = step_id
        self.reason = reason
        self.check_results = check_results or {}
        super().__init__(f"[{step_id}] CHECKPOINT FAILED: {reason}")
