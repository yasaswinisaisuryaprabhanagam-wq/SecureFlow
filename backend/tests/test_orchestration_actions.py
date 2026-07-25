"""Tests for the deterministic action recommendation logic."""

import pytest

from app.orchestration.actions import build_orchestration_actions
from app.orchestration.chain import ArtifactInfo, ProjectArtifactChain
from app.orchestration.state import evaluate_project_sdlc_state


def _empty_chain() -> ProjectArtifactChain:
    return ProjectArtifactChain(
        project_id="p1", project_name="Test", project_description=None
    )


def _approved(gate=None):
    return ArtifactInfo(id="a1", title="T", status="approved", gate_result=gate)


def test_planning_action_has_correct_route():
    chain = _empty_chain()
    state = evaluate_project_sdlc_state(chain)
    actions = build_orchestration_actions(state, "p1")
    assert actions.next_recommended_action is not None
    assert actions.next_recommended_action.action_type == "generate_planning_draft"
    assert "/projects/p1/planning" in actions.next_recommended_action.target_route


def test_design_action_has_correct_route():
    chain = _empty_chain()
    chain.planning = _approved()
    state = evaluate_project_sdlc_state(chain)
    actions = build_orchestration_actions(state, "p1")
    assert actions.next_recommended_action.action_type == "generate_design_artifact"
    assert "/projects/p1/design" in actions.next_recommended_action.target_route


def test_security_review_action_has_correct_route():
    chain = _empty_chain()
    chain.planning = _approved()
    chain.design = _approved()
    state = evaluate_project_sdlc_state(chain)
    actions = build_orchestration_actions(state, "p1")
    assert actions.next_recommended_action.action_type == "generate_security_review"
    assert "security-reviews" in actions.next_recommended_action.target_route


def test_development_plan_action_has_correct_route():
    chain = _empty_chain()
    chain.planning = _approved()
    chain.design = _approved()
    chain.security_review = _approved(gate="pass")
    state = evaluate_project_sdlc_state(chain)
    actions = build_orchestration_actions(state, "p1")
    assert actions.next_recommended_action.action_type == "generate_development_plan"
    assert "development-plans" in actions.next_recommended_action.target_route


def test_code_review_action_has_correct_route():
    chain = _empty_chain()
    chain.planning = _approved()
    chain.design = _approved()
    chain.security_review = _approved(gate="pass")
    chain.development_plan = _approved()
    state = evaluate_project_sdlc_state(chain)
    actions = build_orchestration_actions(state, "p1")
    assert actions.next_recommended_action.action_type == "generate_code_review"
    assert "code-reviews" in actions.next_recommended_action.target_route


def test_test_plan_action_has_correct_route():
    chain = _empty_chain()
    chain.planning = _approved()
    chain.design = _approved()
    chain.security_review = _approved(gate="pass")
    chain.development_plan = _approved()
    chain.code_review = _approved(gate="pass")
    state = evaluate_project_sdlc_state(chain)
    actions = build_orchestration_actions(state, "p1")
    assert actions.next_recommended_action.action_type == "generate_test_plan"
    assert "test-plans" in actions.next_recommended_action.target_route


def test_security_test_plan_action_has_correct_route():
    chain = _empty_chain()
    chain.planning = _approved()
    chain.design = _approved()
    chain.security_review = _approved(gate="pass")
    chain.development_plan = _approved()
    chain.code_review = _approved(gate="pass")
    chain.test_plan = _approved()
    state = evaluate_project_sdlc_state(chain)
    actions = build_orchestration_actions(state, "p1")
    assert actions.next_recommended_action.action_type == "generate_security_test_plan"
    assert "security-test-plans" in actions.next_recommended_action.target_route


def test_deployment_readiness_action_has_correct_route():
    chain = _empty_chain()
    chain.planning = _approved()
    chain.design = _approved()
    chain.security_review = _approved(gate="pass")
    chain.development_plan = _approved()
    chain.code_review = _approved(gate="pass")
    chain.test_plan = _approved()
    chain.security_test_plan = _approved(gate="ready")
    state = evaluate_project_sdlc_state(chain)
    actions = build_orchestration_actions(state, "p1")
    assert actions.next_recommended_action.action_type == "generate_deployment_readiness"
    assert "deployment-readiness" in actions.next_recommended_action.target_route


def test_blocked_actions_include_blocked_reason():
    chain = _empty_chain()
    state = evaluate_project_sdlc_state(chain)
    actions = build_orchestration_actions(state, "p1")
    for blocked in actions.blocked_actions:
        assert blocked.allowed is False
        assert blocked.blocked_reason is not None
        assert len(blocked.blocked_reason) > 0


def test_available_actions_include_security_notes():
    chain = _empty_chain()
    chain.planning = _approved()
    chain.design = _approved()
    state = evaluate_project_sdlc_state(chain)
    actions = build_orchestration_actions(state, "p1")
    # Security review action should have security notes
    assert actions.next_recommended_action.action_type == "generate_security_review"
    assert len(actions.next_recommended_action.security_notes) > 0
