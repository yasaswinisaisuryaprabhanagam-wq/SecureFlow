"""Deterministic test readiness evaluator.

Computes whether a code review + project state is ready for test plan generation.
This is NOT produced by the LLM — it is a deterministic check based on artifact states.
"""

from dataclasses import dataclass
from enum import Enum


class ReadinessStatus(str, Enum):
    ready_for_test_authoring = "ready_for_test_authoring"
    conditional_ready = "conditional_ready"
    blocked = "blocked"
    needs_human_review = "needs_human_review"


@dataclass
class ReadinessResult:
    """Result of a deterministic readiness evaluation."""
    status: ReadinessStatus
    reason: str
    warnings: list[str]
    blockers: list[str]

    @property
    def allows_approval(self) -> bool:
        return self.status in (
            ReadinessStatus.ready_for_test_authoring,
            ReadinessStatus.conditional_ready,
        )


def evaluate_test_readiness(
    code_review_status: str,
    code_review_gate_result: str | None,
    code_review_diff_hash: str | None,
    submitted_diff_hash: str,
    dev_plan_status: str,
    planning_draft_status: str | None,
    design_artifact_status: str | None,
    security_review_status: str | None,
) -> ReadinessResult:
    """Evaluate whether the project is ready for test plan generation.

    Rules (applied in priority order):
    1. Code review must be approved → blocked if not
    2. Code review gate_result must be "pass" → blocked if not
    3. Submitted diff_hash must match code_review.diff_hash → blocked if mismatch
    4. Development plan must be approved → blocked if not
    5. Planning draft should be approved → warning if not (conditional_ready)
    6. Design artifact should be approved → warning if not (conditional_ready)
    7. Security review should be approved → warning if not (conditional_ready)
    8. All checks pass → ready_for_test_authoring
    """
    blockers: list[str] = []
    warnings: list[str] = []

    # Critical blockers
    if code_review_status != "approved":
        blockers.append(
            f"Code review must be approved. Current status: '{code_review_status}'"
        )

    if code_review_gate_result != "pass":
        blockers.append(
            f"Code review gate must be 'pass'. Current gate: '{code_review_gate_result}'"
        )

    if code_review_diff_hash != submitted_diff_hash:
        blockers.append(
            "Submitted diff_hash does not match the code review diff_hash. "
            "Submit the same diff that was reviewed."
        )

    if dev_plan_status != "approved":
        blockers.append(
            f"Development plan must be approved. Current status: '{dev_plan_status}'"
        )

    # Warnings (non-blocking)
    if planning_draft_status and planning_draft_status != "approved":
        warnings.append(
            f"Planning draft is not approved (status: '{planning_draft_status}'). "
            "Test plan may have incomplete context."
        )

    if design_artifact_status and design_artifact_status != "approved":
        warnings.append(
            f"Design artifact is not approved (status: '{design_artifact_status}'). "
            "Test plan may have incomplete context."
        )

    if security_review_status and security_review_status != "approved":
        warnings.append(
            f"Security review is not approved (status: '{security_review_status}'). "
            "Test plan may miss security test coverage."
        )

    if blockers:
        return ReadinessResult(
            status=ReadinessStatus.blocked,
            reason="Cannot generate test plan: " + "; ".join(blockers),
            warnings=warnings,
            blockers=blockers,
        )

    if warnings:
        return ReadinessResult(
            status=ReadinessStatus.conditional_ready,
            reason="Test plan generation possible with warnings: " + "; ".join(warnings),
            warnings=warnings,
            blockers=[],
        )

    return ReadinessResult(
        status=ReadinessStatus.ready_for_test_authoring,
        reason="All prerequisites met. Ready for test plan generation.",
        warnings=[],
        blockers=[],
    )
