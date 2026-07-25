"""Tests for the deterministic test readiness evaluator."""

import pytest

from app.test_plans.readiness import (
    ReadinessResult,
    ReadinessStatus,
    evaluate_test_readiness,
)


def test_all_approved_and_matching_hash():
    result = evaluate_test_readiness(
        code_review_status="approved",
        code_review_gate_result="pass",
        code_review_diff_hash="abc123",
        submitted_diff_hash="abc123",
        dev_plan_status="approved",
        planning_draft_status="approved",
        design_artifact_status="approved",
        security_review_status="approved",
    )
    assert result.status == ReadinessStatus.ready_for_test_authoring
    assert result.allows_approval is True
    assert len(result.blockers) == 0
    assert len(result.warnings) == 0


def test_code_review_not_approved_blocks():
    result = evaluate_test_readiness(
        code_review_status="generated",
        code_review_gate_result="pass",
        code_review_diff_hash="abc123",
        submitted_diff_hash="abc123",
        dev_plan_status="approved",
        planning_draft_status="approved",
        design_artifact_status="approved",
        security_review_status="approved",
    )
    assert result.status == ReadinessStatus.blocked
    assert result.allows_approval is False
    assert "Code review must be approved" in result.blockers[0]


def test_code_review_gate_not_pass_blocks():
    result = evaluate_test_readiness(
        code_review_status="approved",
        code_review_gate_result="changes_requested",
        code_review_diff_hash="abc123",
        submitted_diff_hash="abc123",
        dev_plan_status="approved",
        planning_draft_status="approved",
        design_artifact_status="approved",
        security_review_status="approved",
    )
    assert result.status == ReadinessStatus.blocked
    assert any("gate must be 'pass'" in b for b in result.blockers)


def test_diff_hash_mismatch_blocks():
    result = evaluate_test_readiness(
        code_review_status="approved",
        code_review_gate_result="pass",
        code_review_diff_hash="abc123",
        submitted_diff_hash="different_hash",
        dev_plan_status="approved",
        planning_draft_status="approved",
        design_artifact_status="approved",
        security_review_status="approved",
    )
    assert result.status == ReadinessStatus.blocked
    assert any("diff_hash does not match" in b for b in result.blockers)


def test_dev_plan_not_approved_blocks():
    result = evaluate_test_readiness(
        code_review_status="approved",
        code_review_gate_result="pass",
        code_review_diff_hash="abc123",
        submitted_diff_hash="abc123",
        dev_plan_status="generated",
        planning_draft_status="approved",
        design_artifact_status="approved",
        security_review_status="approved",
    )
    assert result.status == ReadinessStatus.blocked
    assert any("Development plan must be approved" in b for b in result.blockers)


def test_planning_draft_not_approved_warns():
    result = evaluate_test_readiness(
        code_review_status="approved",
        code_review_gate_result="pass",
        code_review_diff_hash="abc123",
        submitted_diff_hash="abc123",
        dev_plan_status="approved",
        planning_draft_status="generated",
        design_artifact_status="approved",
        security_review_status="approved",
    )
    assert result.status == ReadinessStatus.conditional_ready
    assert result.allows_approval is True
    assert any("Planning draft" in w for w in result.warnings)


def test_design_artifact_not_approved_warns():
    result = evaluate_test_readiness(
        code_review_status="approved",
        code_review_gate_result="pass",
        code_review_diff_hash="abc123",
        submitted_diff_hash="abc123",
        dev_plan_status="approved",
        planning_draft_status="approved",
        design_artifact_status="generated",
        security_review_status="approved",
    )
    assert result.status == ReadinessStatus.conditional_ready
    assert any("Design artifact" in w for w in result.warnings)


def test_security_review_not_approved_warns():
    result = evaluate_test_readiness(
        code_review_status="approved",
        code_review_gate_result="pass",
        code_review_diff_hash="abc123",
        submitted_diff_hash="abc123",
        dev_plan_status="approved",
        planning_draft_status="approved",
        design_artifact_status="approved",
        security_review_status="generated",
    )
    assert result.status == ReadinessStatus.conditional_ready
    assert any("Security review" in w for w in result.warnings)


def test_multiple_blockers_reported():
    result = evaluate_test_readiness(
        code_review_status="generated",
        code_review_gate_result="blocked",
        code_review_diff_hash="abc",
        submitted_diff_hash="xyz",
        dev_plan_status="generated",
        planning_draft_status=None,
        design_artifact_status=None,
        security_review_status=None,
    )
    assert result.status == ReadinessStatus.blocked
    assert len(result.blockers) >= 3


def test_none_optional_statuses_no_warning():
    """When optional artifacts are None, no warnings produced."""
    result = evaluate_test_readiness(
        code_review_status="approved",
        code_review_gate_result="pass",
        code_review_diff_hash="abc123",
        submitted_diff_hash="abc123",
        dev_plan_status="approved",
        planning_draft_status=None,
        design_artifact_status=None,
        security_review_status=None,
    )
    assert result.status == ReadinessStatus.ready_for_test_authoring
    assert len(result.warnings) == 0


def test_blocked_does_not_allow_approval():
    result = evaluate_test_readiness(
        code_review_status="rejected",
        code_review_gate_result="pass",
        code_review_diff_hash="abc",
        submitted_diff_hash="abc",
        dev_plan_status="approved",
        planning_draft_status="approved",
        design_artifact_status="approved",
        security_review_status="approved",
    )
    assert result.allows_approval is False


def test_gate_result_none_blocks():
    result = evaluate_test_readiness(
        code_review_status="approved",
        code_review_gate_result=None,
        code_review_diff_hash="abc123",
        submitted_diff_hash="abc123",
        dev_plan_status="approved",
        planning_draft_status="approved",
        design_artifact_status="approved",
        security_review_status="approved",
    )
    assert result.status == ReadinessStatus.blocked
    assert any("gate must be 'pass'" in b for b in result.blockers)
