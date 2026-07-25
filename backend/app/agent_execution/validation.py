"""Validation logic for agent execution requests."""

from dataclasses import dataclass
from typing import Optional

from app.agent_execution.input_requirements import get_input_requirements, is_action_executable
from app.agent_execution.stale_check import StaleCheckResult, check_execution_request_staleness
from app.orchestration.state import ProjectSDLCState


@dataclass
class ValidationResult:
    valid: bool
    error: Optional[str] = None


_APPROVABLE_STATUSES = {"ready_for_approval"}
_CANCELLABLE_STATUSES = {"proposed", "inputs_required", "ready_for_approval", "approved"}
_REJECTABLE_STATUSES = {"proposed", "inputs_required", "ready_for_approval", "approved"}


def validate_for_approval(
    request_status: str,
    request_action_type: str,
    request_deterministic_state_json: str | None,
    current_state: ProjectSDLCState,
    current_gate: str,
) -> ValidationResult:
    """Validate that an execution request can be approved."""
    if request_status not in _APPROVABLE_STATUSES:
        return ValidationResult(False, f"Request must be 'ready_for_approval' to approve, got '{request_status}'.")

    if not is_action_executable(request_action_type):
        return ValidationResult(False, f"Action '{request_action_type}' is not executable.")

    stale = check_execution_request_staleness(
        request_action_type, request_deterministic_state_json,
        current_state, current_gate,
    )
    if stale.is_stale:
        return ValidationResult(False, f"Request is stale: {stale.reason}")

    return ValidationResult(True)


def validate_for_execution(
    request_status: str,
    request_action_type: str,
    request_deterministic_state_json: str | None,
    provided_inputs: dict | None,
    runtime_inputs: dict | None,
    current_state: ProjectSDLCState,
    current_gate: str,
) -> ValidationResult:
    """Validate that an execution request can be executed."""
    if request_status != "approved":
        return ValidationResult(False, f"Request must be 'approved' to execute, got '{request_status}'.")

    if not is_action_executable(request_action_type):
        return ValidationResult(False, f"Action '{request_action_type}' is not executable.")

    stale = check_execution_request_staleness(
        request_action_type, request_deterministic_state_json,
        current_state, current_gate,
    )
    if stale.is_stale:
        return ValidationResult(False, f"Request is stale: {stale.reason}")

    reqs = get_input_requirements(request_action_type)
    if reqs is None:
        return ValidationResult(False, f"No input requirements for '{request_action_type}'.")

    # Check stored inputs
    stored = provided_inputs or {}
    for inp in reqs.stored_inputs:
        if inp.required and not stored.get(inp.name):
            return ValidationResult(False, f"Missing required input: {inp.name}")
        val = stored.get(inp.name, "")
        if val and len(str(val)) > inp.max_length:
            return ValidationResult(False, f"Input '{inp.name}' exceeds max length {inp.max_length}.")
        if inp.options and val and val not in inp.options:
            return ValidationResult(False, f"Invalid value for '{inp.name}': must be one of {inp.options}.")

    # Check runtime inputs
    rt = runtime_inputs or {}
    for inp in reqs.runtime_inputs:
        if inp.required and not rt.get(inp.name):
            return ValidationResult(False, f"Missing required runtime input: {inp.name}")
        val = rt.get(inp.name, "")
        if val and len(str(val)) > inp.max_length:
            return ValidationResult(False, f"Runtime input '{inp.name}' exceeds max length.")

    return ValidationResult(True)


def validate_for_rejection(request_status: str) -> ValidationResult:
    if request_status not in _REJECTABLE_STATUSES:
        return ValidationResult(False, f"Cannot reject request with status '{request_status}'.")
    return ValidationResult(True)


def validate_for_cancellation(request_status: str) -> ValidationResult:
    if request_status not in _CANCELLABLE_STATUSES:
        return ValidationResult(False, f"Cannot cancel request with status '{request_status}'.")
    return ValidationResult(True)


def validate_stored_inputs(
    action_type: str, inputs: dict, max_input_chars: int = 60000,
) -> ValidationResult:
    """Validate stored inputs against requirements."""
    reqs = get_input_requirements(action_type)
    if reqs is None:
        return ValidationResult(False, f"Unknown action type: {action_type}")

    for inp in reqs.stored_inputs:
        val = inputs.get(inp.name)
        if inp.required and not val:
            continue  # Will be required at approval time
        if val is not None:
            if len(str(val)) > min(inp.max_length, max_input_chars):
                return ValidationResult(False, f"Input '{inp.name}' exceeds max length.")
            if inp.options and val not in inp.options:
                return ValidationResult(False, f"Invalid value for '{inp.name}': must be one of {inp.options}.")

    return ValidationResult(True)
