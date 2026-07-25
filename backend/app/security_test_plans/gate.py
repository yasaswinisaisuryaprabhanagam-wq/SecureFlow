"""Deterministic Security Test Plan Gate evaluation.

Evaluates the parsed LLM output to determine the plan gate result.
This is computed by backend logic, NOT trusted from the LLM.
"""

from dataclasses import dataclass
from enum import Enum

from app.agents.security_test_schemas import SecurityTestAgentOutput


class SecurityTestPlanGateStatus(str, Enum):
    ready = "ready"
    changes_requested = "changes_requested"
    blocked = "blocked"
    needs_human_review = "needs_human_review"


@dataclass
class SecurityTestPlanGateResult:
    status: SecurityTestPlanGateStatus
    reason: str

    @property
    def allows_approval(self) -> bool:
        return self.status == SecurityTestPlanGateStatus.ready


def evaluate_security_test_plan_gate(
    output: SecurityTestAgentOutput,
) -> SecurityTestPlanGateResult:
    """Evaluate the plan gate result from validated output.

    Rules (priority order):
    1. Any blocker gap finding → blocked
    2. Any high/medium gap marked required_before_security_validation → changes_requested
    3. Unresolved human review dependency → needs_human_review
    4. Only low/info gaps or no gaps → ready
    """
    has_blocker = False
    has_required_high_medium = False
    has_human_review_dependency = False

    for gap in output.gap_findings:
        if gap.severity.value == "blocker":
            has_blocker = True
        if gap.severity.value in ("high", "medium") and gap.required_before_security_validation:
            has_required_high_medium = True

    # Check for human review notes indicating unresolved dependency
    for note in output.human_review_notes:
        lower = note.lower()
        if "requires human" in lower or "manual review required" in lower or "human decision needed" in lower:
            has_human_review_dependency = True

    if has_blocker:
        return SecurityTestPlanGateResult(
            status=SecurityTestPlanGateStatus.blocked,
            reason="Blocker-severity gap finding detected.",
        )

    if has_required_high_medium:
        return SecurityTestPlanGateResult(
            status=SecurityTestPlanGateStatus.changes_requested,
            reason="High or medium gap finding requires resolution before security validation.",
        )

    if has_human_review_dependency:
        return SecurityTestPlanGateResult(
            status=SecurityTestPlanGateStatus.needs_human_review,
            reason="Unresolved human review dependency detected.",
        )

    return SecurityTestPlanGateResult(
        status=SecurityTestPlanGateStatus.ready,
        reason="No blocking gaps. Plan is ready for approval.",
    )
