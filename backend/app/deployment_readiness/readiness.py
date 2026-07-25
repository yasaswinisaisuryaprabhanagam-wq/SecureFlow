"""Deterministic Deployment Readiness evaluation.

This module evaluates whether the full artifact chain is ready for
deployment readiness generation. Purely deterministic — does NOT
rely on LLM output for decisions.
"""

from dataclasses import dataclass, field
from enum import Enum


class DeploymentReadinessStatus(str, Enum):
    ready_for_release_preparation = "ready_for_release_preparation"
    conditional_ready = "conditional_ready"
    blocked = "blocked"
    needs_human_review = "needs_human_review"


@dataclass
class DeploymentReadinessResult:
    status: DeploymentReadinessStatus
    reason: str
    blockers: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def allows_generation(self) -> bool:
        return self.status in (
            DeploymentReadinessStatus.ready_for_release_preparation,
            DeploymentReadinessStatus.conditional_ready,
        )


def evaluate_deployment_readiness(
    planning_draft_status: str | None,
    design_artifact_status: str | None,
    security_review_status: str | None,
    development_plan_status: str | None,
    code_review_status: str | None,
    code_review_gate_result: str | None,
    test_plan_status: str | None,
    security_test_plan_status: str | None,
    security_test_plan_gate_result: str | None,
    test_plan_diff_hash: str | None,
    code_review_diff_hash: str | None,
    security_test_plan_diff_hash: str | None,
    submitted_diff_hash: str,
) -> DeploymentReadinessResult:
    """Evaluate readiness for deployment readiness generation.

    Returns a deterministic result based on artifact statuses and diff hashes.
    """
    blockers: list[str] = []
    warnings: list[str] = []

    # Required: Planning Draft approved
    if planning_draft_status != "approved":
        blockers.append(
            f"Planning draft status is '{planning_draft_status}', must be 'approved'"
        )

    # Required: Design Artifact approved
    if design_artifact_status != "approved":
        blockers.append(
            f"Design artifact status is '{design_artifact_status}', must be 'approved'"
        )

    # Required: Security Review approved
    if security_review_status != "approved":
        blockers.append(
            f"Security review status is '{security_review_status}', must be 'approved'"
        )

    # Required: Development Plan approved
    if development_plan_status != "approved":
        blockers.append(
            f"Development plan status is '{development_plan_status}', must be 'approved'"
        )

    # Required: Code Review approved
    if code_review_status != "approved":
        blockers.append(
            f"Code review status is '{code_review_status}', must be 'approved'"
        )

    # Required: Code Review gate pass
    if code_review_gate_result != "pass":
        blockers.append(
            f"Code review gate result is '{code_review_gate_result}', must be 'pass'"
        )

    # Required: Test Plan approved
    if test_plan_status != "approved":
        blockers.append(
            f"Test plan status is '{test_plan_status}', must be 'approved'"
        )

    # Required: Security Test Plan approved
    if security_test_plan_status != "approved":
        blockers.append(
            f"Security test plan status is '{security_test_plan_status}', must be 'approved'"
        )

    # Required: Security Test Plan gate ready
    if security_test_plan_gate_result != "ready":
        blockers.append(
            f"Security test plan gate result is '{security_test_plan_gate_result}', must be 'ready'"
        )

    # Required: Diff hash matches security test plan
    if security_test_plan_diff_hash and submitted_diff_hash != security_test_plan_diff_hash:
        blockers.append(
            "Submitted diff hash does not match security test plan diff hash"
        )

    # Required: Diff hash matches test plan
    if test_plan_diff_hash and submitted_diff_hash != test_plan_diff_hash:
        blockers.append(
            "Submitted diff hash does not match test plan diff hash"
        )

    # Required: Diff hash matches code review
    if code_review_diff_hash and submitted_diff_hash != code_review_diff_hash:
        blockers.append(
            "Submitted diff hash does not match code review diff hash"
        )

    if blockers:
        return DeploymentReadinessResult(
            status=DeploymentReadinessStatus.blocked,
            reason=f"Blocked: {'; '.join(blockers)}",
            blockers=blockers,
            warnings=warnings,
        )

    # If we get here, all required checks pass
    return DeploymentReadinessResult(
        status=DeploymentReadinessStatus.ready_for_release_preparation,
        reason="All upstream artifacts approved, code review passed, security test plan ready, diff hashes match.",
        blockers=[],
        warnings=warnings,
    )
