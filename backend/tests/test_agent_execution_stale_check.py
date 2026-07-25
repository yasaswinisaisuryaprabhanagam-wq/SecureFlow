"""Tests for stale request checking."""

import pytest

from app.agent_execution.stale_check import check_execution_request_staleness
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


def test_stale_when_next_action_changes():
    state, gate = _state_and_gate(planning=_approved())
    result = check_execution_request_staleness(
        "generate_planning_draft", None, state, gate,
    )
    assert result.is_stale is True
    assert "generate_planning_draft" in result.reason


def test_stale_when_upstream_approved_artifact_changes():
    # Design is now needed, but request was for planning
    state, gate = _state_and_gate(planning=_approved())
    result = check_execution_request_staleness(
        "generate_planning_draft", None, state, gate,
    )
    assert result.is_stale is True


def test_stale_when_project_blocked():
    state, gate = _state_and_gate(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="fail"),
    )
    result = check_execution_request_staleness(
        "generate_development_plan", None, state, gate,
    )
    assert result.is_stale is True
    assert "blocked" in result.reason.lower()


def test_stale_when_project_needs_human_review():
    c = ProjectArtifactChain(project_id="p1", project_name="T", project_description=None)
    c.ambiguous_stages = ["planning"]
    c.planning = ArtifactInfo(id="g1", title="T", status="generated")
    state = evaluate_project_sdlc_state(c)
    gate = evaluate_orchestration_gate(state)
    result = check_execution_request_staleness(
        "generate_planning_draft", None, state, gate,
    )
    assert result.is_stale is True
    assert "human review" in result.reason.lower()


def test_not_stale_when_action_matches():
    state, gate = _state_and_gate()
    result = check_execution_request_staleness(
        "generate_planning_draft", None, state, gate,
    )
    assert result.is_stale is False


def test_stale_reason_is_safe():
    state, gate = _state_and_gate(planning=_approved())
    result = check_execution_request_staleness(
        "generate_planning_draft", None, state, gate,
    )
    assert result.is_stale is True
    assert "api_key" not in result.reason.lower()
    assert "secret" not in result.reason.lower()
