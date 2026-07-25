"""Tests for execution request validation."""

import pytest

from app.agent_execution.validation import (
    validate_for_approval,
    validate_for_cancellation,
    validate_for_execution,
    validate_for_rejection,
    validate_stored_inputs,
)
from app.orchestration.chain import ArtifactInfo, ProjectArtifactChain
from app.orchestration.gate import evaluate_orchestration_gate
from app.orchestration.state import evaluate_project_sdlc_state


def _state_and_gate(**kwargs):
    c = ProjectArtifactChain(project_id="p1", project_name="T", project_description=None)
    for k, v in kwargs.items():
        setattr(c, k, v)
    state = evaluate_project_sdlc_state(c)
    gate = evaluate_orchestration_gate(state)
    return state, gate


def _approved(gate=None):
    return ArtifactInfo(id="a1", title="T", status="approved", gate_result=gate)


def test_cannot_approve_with_missing_inputs():
    state, gate = _state_and_gate()
    v = validate_for_approval("inputs_required", "generate_planning_draft", None, state, gate)
    assert v.valid is False
    assert "ready_for_approval" in v.error


def test_cannot_approve_stale_request():
    state, gate = _state_and_gate(planning=_approved())
    v = validate_for_approval("ready_for_approval", "generate_planning_draft", None, state, gate)
    assert v.valid is False
    assert "stale" in v.error.lower()


def test_cannot_execute_unapproved():
    state, gate = _state_and_gate()
    v = validate_for_execution("ready_for_approval", "generate_planning_draft", None, {}, {}, state, gate)
    assert v.valid is False


def test_cannot_execute_rejected():
    state, gate = _state_and_gate()
    v = validate_for_execution("rejected", "generate_planning_draft", None, {}, {}, state, gate)
    assert v.valid is False


def test_cannot_execute_cancelled():
    state, gate = _state_and_gate()
    v = validate_for_execution("cancelled", "generate_planning_draft", None, {}, {}, state, gate)
    assert v.valid is False


def test_cannot_execute_executed_again():
    state, gate = _state_and_gate()
    v = validate_for_execution("executed", "generate_planning_draft", None, {}, {}, state, gate)
    assert v.valid is False


def test_cannot_execute_failed_again():
    state, gate = _state_and_gate()
    v = validate_for_execution("failed", "generate_planning_draft", None, {}, {}, state, gate)
    assert v.valid is False


def test_cannot_execute_stale():
    state, gate = _state_and_gate(planning=_approved())
    v = validate_for_execution("approved", "generate_planning_draft", None, {}, {}, state, gate)
    assert v.valid is False
    assert "stale" in v.error.lower()


def test_cannot_execute_with_missing_runtime_diff():
    state, gate = _state_and_gate(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
        development_plan=_approved(),
    )
    v = validate_for_execution(
        "approved", "generate_code_review", None,
        {"title": "CR"}, {},  # missing diff_text
        state, gate,
    )
    assert v.valid is False
    assert "diff_text" in v.error.lower() or "runtime" in v.error.lower()


def test_client_cannot_set_owner_id():
    # owner_id is not in any input requirement
    from app.agent_execution.input_requirements import get_input_requirements
    reqs = get_input_requirements("generate_planning_draft")
    names = [f.name for f in reqs.stored_inputs + reqs.runtime_inputs]
    assert "owner_id" not in names


def test_client_cannot_set_status():
    from app.agent_execution.input_requirements import get_input_requirements
    reqs = get_input_requirements("generate_planning_draft")
    names = [f.name for f in reqs.stored_inputs + reqs.runtime_inputs]
    assert "status" not in names


def test_client_cannot_set_result_artifact_id():
    from app.agent_execution.input_requirements import get_input_requirements
    reqs = get_input_requirements("generate_planning_draft")
    names = [f.name for f in reqs.stored_inputs + reqs.runtime_inputs]
    assert "result_artifact_id" not in names


def test_validate_stored_inputs_rejects_invalid_env():
    v = validate_stored_inputs("generate_deployment_readiness", {
        "title": "T", "target_environment": "invalid_env",
    })
    assert v.valid is False
