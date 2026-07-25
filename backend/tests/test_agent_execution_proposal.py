"""Tests for execution proposal logic."""

import pytest

from app.agent_execution.proposal import build_execution_proposal
from app.agent_execution.input_requirements import is_action_executable
from app.orchestration.chain import ArtifactInfo, ProjectArtifactChain
from app.orchestration.gate import evaluate_orchestration_gate
from app.orchestration.state import evaluate_project_sdlc_state


def _chain(**kwargs):
    c = ProjectArtifactChain(project_id="p1", project_name="T", project_description=None)
    for k, v in kwargs.items():
        setattr(c, k, v)
    return c


def _approved(gate=None):
    return ArtifactInfo(id="a1", title="T", status="approved", gate_result=gate)


def test_planning_needed_proposes_generate_planning_draft():
    chain = _chain()
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    proposal = build_execution_proposal(state, gate)
    assert proposal.is_executable is True
    assert proposal.action_type == "generate_planning_draft"
    assert proposal.specialist_agent == "planning_agent"


def test_design_needed_proposes_generate_design_artifact():
    chain = _chain(planning=_approved())
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    proposal = build_execution_proposal(state, gate)
    assert proposal.is_executable is True
    assert proposal.action_type == "generate_design_artifact"


def test_approval_needed_not_executable():
    chain = _chain(planning=ArtifactInfo(id="g1", title="T", status="generated"))
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    proposal = build_execution_proposal(state, gate)
    assert proposal.is_executable is False
    assert proposal.navigation_guidance is not None


def test_blocked_state_not_executable():
    chain = _chain(
        planning=_approved(),
        design=_approved(),
        security_review=_approved(gate="fail"),
    )
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    proposal = build_execution_proposal(state, gate)
    assert proposal.is_executable is False


def test_needs_human_review_not_executable():
    chain = _chain()
    chain.ambiguous_stages = ["planning"]
    chain.planning = ArtifactInfo(id="g1", title="T", status="generated")
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    proposal = build_execution_proposal(state, gate)
    assert proposal.is_executable is False


def test_proposal_includes_required_inputs():
    chain = _chain()
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    proposal = build_execution_proposal(state, gate)
    assert proposal.required_inputs is not None
    names = [i["name"] for i in proposal.required_inputs]
    assert "title" in names
    assert "idea" in names


def test_proposal_includes_prerequisites():
    chain = _chain(planning=_approved())
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    proposal = build_execution_proposal(state, gate)
    assert proposal.prerequisites is not None
    assert len(proposal.prerequisites) > 0


def test_proposal_includes_security_notes():
    chain = _chain(planning=_approved(), design=_approved())
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    proposal = build_execution_proposal(state, gate)
    assert proposal.security_notes is not None
    assert len(proposal.security_notes) > 0


def test_non_executable_action_rejected():
    assert is_action_executable("approve_or_reject_planning_draft") is False
    assert is_action_executable("resolve_artifact_ambiguity") is False
    assert is_action_executable("prepare_manual_release_or_future_deployment_execution") is False
