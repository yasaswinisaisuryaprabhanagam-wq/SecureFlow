"""Deterministic Security Test Readiness evaluation.

This module evaluates whether the full artifact chain is ready for
security test plan generation. It is purely deterministic and does NOT
rely on LLM output for decisions.
"""

from dataclasses import dataclass, field
from enum import Enum


class SecurityTestReadinessStatus(str, Enum):
    ready_for_security_test_authoring = "ready_for_security_test_authoring"
    conditional_ready = "conditional_ready"
    blocked = "blocked"
    needs_human_review = "needs_human_review"


@dataclass
class SecurityTestReadinessResult:
    status: SecurityTestReadinessStatus
    reason: str
    blockers: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def allows_generation(self) -> bool:
        return self.status in (
            SecurityTestReadinessStatus.ready_for_security_test_authoring,
            SecurityTestReadinessStatus.conditional_ready,
        )


def evaluate_security_test_readiness(
    planning_draft_status: str | None,
    design_artifact_status: str | None,
    security_review_status: str | None,
    development_plan_status: str | None,
    code_review_status: str | None,
    code_review_gate_result: str | None,
    test_plan_status: str | None,
    test_plan_diff_hash: str | None,
    code_review_diff_hash: str | None,
    submitted_diff_hash: str,
) -> SecurityTestReadinessResult:
    """Evaluate readiness for security test plan generation.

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
        return SecurityTestReadinessResult(
            status=SecurityTestReadinessStatus.blocked,
            reason=f"Blocked: {'; '.join(blockers)}",
            blockers=blockers,
            warnings=warnings,
        )

    # If we get here, all required checks pass
    return SecurityTestReadinessResult(
        status=SecurityTestReadinessStatus.ready_for_security_test_authoring,
        reason="All upstream artifacts approved, code review passed, test plan approved, diff hashes match.",
        blockers=[],
        warnings=warnings,
    )
