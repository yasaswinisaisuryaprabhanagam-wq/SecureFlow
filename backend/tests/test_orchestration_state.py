"""Tests for the deterministic SDLC state evaluator."""

import pytest

from app.orchestration.chain import ArtifactInfo, ProjectArtifactChain
from app.orchestration.state import evaluate_project_sdlc_state


def _empty_chain() -> ProjectArtifactChain:
    return ProjectArtifactChain(
        project_id="p1", project_name="Test", project_description=None
    )


def _chain_with(**kwargs) -> ProjectArtifactChain:
    chain = _empty_chain()
    for stage, info in kwargs.items():
        setattr(chain, stage, info)
    return chain


def _approved(gate=None):
    return ArtifactInfo(id="a1", title="T", status="approved", gate_result=gate)


def _generated(gate=None):
    return ArtifactInfo(id="g1", title="G", status="generated", gate_result=gate)


def test_no_planning_draft_returns_planning_needed():
    state = evaluate_project_sdlc_state(_empty_chain())
    assert state.current_stage == "planning_needed"
    assert state.next_action_type == "generate_planning_draft"
    assert state.lifecycle_status == "not_started"


def test_generated_planning_returns_planning_ready():
    chain = _chain_with(planning=_generated())
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "planning_ready_for_approval"
    assert state.next_action_type == "approve_or_reject_planning_draft"


def test_approved_planning_no_design_returns_design_needed():
    chain = _chain_with(planning=_approved())
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "design_needed"
    assert state.next_action_type == "generate_design_artifact"


def test_generated_design_returns_design_ready():
    chain = _chain_with(planning=_approved(), design=_generated())
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "design_ready_for_approval"


def test_approved_design_no_security_review_returns_security_needed():
    chain = _chain_with(planning=_approved(), design=_approved())
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "security_design_review_needed"


def test_generated_security_review_returns_review_ready():
    chain = _chain_with(
        planning=_approved(), design=_approved(),
        security_review=_generated(gate="conditional_pass"),
    )
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "security_design_review_ready_for_approval"


def test_approved_security_review_no_dev_plan_returns_dev_needed():
    chain = _chain_with(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
    )
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "development_plan_needed"


def test_approved_dev_plan_no_code_review_returns_code_review_needed():
    chain = _chain_with(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
        development_plan=_approved(),
    )
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "code_review_needed"


def test_generated_non_pass_code_review_blocks_approval():
    chain = _chain_with(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
        development_plan=_approved(),
        code_review=_generated(gate="fail"),
    )
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "code_review_ready_for_approval"
    # Notes should mention blocking
    cr_stage = [s for s in state.stage_results if s.stage == "code_review"][0]
    assert any("blocked" in n.lower() or "fail" in n.lower() for n in cr_stage.notes)


def test_approved_pass_code_review_no_test_plan_returns_test_needed():
    chain = _chain_with(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
        development_plan=_approved(),
        code_review=_approved(gate="pass"),
    )
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "test_plan_needed"


def test_approved_test_plan_no_stp_returns_stp_needed():
    chain = _chain_with(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
        development_plan=_approved(),
        code_review=_approved(gate="pass"),
        test_plan=_approved(),
    )
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "security_test_plan_needed"


def test_generated_non_ready_stp_blocks_approval():
    chain = _chain_with(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
        development_plan=_approved(),
        code_review=_approved(gate="pass"),
        test_plan=_approved(),
        security_test_plan=_generated(gate="not_ready"),
    )
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "security_test_plan_ready_for_approval"


def test_approved_ready_stp_no_dr_returns_dr_needed():
    chain = _chain_with(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
        development_plan=_approved(),
        code_review=_approved(gate="pass"),
        test_plan=_approved(),
        security_test_plan=_approved(gate="ready"),
    )
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "deployment_readiness_needed"


def test_generated_non_ready_dr_blocks_approval():
    chain = _chain_with(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
        development_plan=_approved(),
        code_review=_approved(gate="pass"),
        test_plan=_approved(),
        security_test_plan=_approved(gate="ready"),
        deployment_readiness=_generated(gate="blocked"),
    )
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "deployment_readiness_ready_for_approval"


def test_approved_ready_dr_returns_release_ready():
    chain = _chain_with(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
        development_plan=_approved(),
        code_review=_approved(gate="pass"),
        test_plan=_approved(),
        security_test_plan=_approved(gate="ready"),
        deployment_readiness=_approved(gate="ready"),
    )
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "release_ready"
    assert state.lifecycle_status == "release_ready"


def test_ambiguous_generates_needs_human_review():
    chain = _empty_chain()
    chain.ambiguous_stages = ["planning"]
    chain.planning = _generated()
    state = evaluate_project_sdlc_state(chain)
    assert state.current_stage == "needs_human_review"
    assert state.next_action_type == "resolve_artifact_ambiguity"


def test_completion_percent_scales_with_approved_stages():
    chain = _chain_with(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
    )
    state = evaluate_project_sdlc_state(chain)
    # 3 approved out of 8 stages, each ~12%
    assert state.completion_percent >= 36
    assert state.completion_percent <= 40
