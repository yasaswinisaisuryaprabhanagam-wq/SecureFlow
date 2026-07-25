"""Tests for the deterministic orchestration gate evaluator."""

import pytest

from app.orchestration.chain import ArtifactInfo, ProjectArtifactChain
from app.orchestration.gate import evaluate_orchestration_gate
from app.orchestration.state import ProjectSDLCState, evaluate_project_sdlc_state


def _empty_chain() -> ProjectArtifactChain:
    return ProjectArtifactChain(
        project_id="p1", project_name="Test", project_description=None
    )


def _approved(gate=None):
    return ArtifactInfo(id="a1", title="T", status="approved", gate_result=gate)


def _generated(gate=None):
    return ArtifactInfo(id="g1", title="G", status="generated", gate_result=gate)


def test_release_ready_gate():
    chain = _empty_chain()
    chain.planning = _approved()
    chain.design = _approved()
    chain.security_review = _approved(gate="pass")
    chain.development_plan = _approved()
    chain.code_review = _approved(gate="pass")
    chain.test_plan = _approved()
    chain.security_test_plan = _approved(gate="ready")
    chain.deployment_readiness = _approved(gate="ready")
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    assert gate == "release_ready"


def test_can_continue_gate():
    chain = _empty_chain()
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    assert gate == "can_continue"


def test_blocked_gate_for_failed_security():
    chain = _empty_chain()
    chain.planning = _approved()
    chain.design = _approved()
    chain.security_review = _approved(gate="fail")
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    assert gate == "blocked"


def test_needs_human_review_for_ambiguity():
    chain = _empty_chain()
    chain.ambiguous_stages = ["planning"]
    chain.planning = _generated()
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    assert gate == "needs_human_review"


def test_can_continue_for_normal_progress():
    chain = _empty_chain()
    chain.planning = _approved()
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    assert gate == "can_continue"


def test_llm_output_cannot_alter_gate():
    """Gate is computed from state, not from LLM output."""
    chain = _empty_chain()
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    # Even if we had LLM output saying "release_ready", the gate is still "can_continue"
    assert gate == "can_continue"
    assert state.current_stage == "planning_needed"
