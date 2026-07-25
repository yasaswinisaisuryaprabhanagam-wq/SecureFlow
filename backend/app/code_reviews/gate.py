"""Deterministic Code Review gate evaluator.

Computes the final review gate result from validated findings and checklist,
not from LLM output. This ensures the gate is deterministic and trustworthy.
"""

from dataclasses import dataclass
from enum import Enum

from app.agents.code_review_schemas import (
    ChecklistStatus,
    CodeReviewAgentOutput,
    FindingSeverity,
)


class CodeReviewGate(str, Enum):
    passed = "pass"
    changes_requested = "changes_requested"
    blocked = "blocked"
    needs_human_review = "needs_human_review"


class MaxSeverity(str, Enum):
    none = "none"
    observation = "observation"
    quick_win = "quick_win"
    minor = "minor"
    major = "major"
    blocker = "blocker"


# Severity ordering for comparison
_SEVERITY_ORDER = {
    FindingSeverity.observation: 1,
    FindingSeverity.quick_win: 2,
    FindingSeverity.minor: 3,
    FindingSeverity.major: 4,
    FindingSeverity.blocker: 5,
}

_MAX_SEVERITY_MAP = {
    FindingSeverity.observation: MaxSeverity.observation,
    FindingSeverity.quick_win: MaxSeverity.quick_win,
    FindingSeverity.minor: MaxSeverity.minor,
    FindingSeverity.major: MaxSeverity.major,
    FindingSeverity.blocker: MaxSeverity.blocker,
}


@dataclass
class CodeReviewGateResult:
    """Result of a deterministic review gate evaluation."""
    gate: CodeReviewGate
    max_severity: MaxSeverity
    reason: str

    @property
    def allows_approval(self) -> bool:
        return self.gate == CodeReviewGate.passed


def evaluate_code_review_gate(output: CodeReviewAgentOutput) -> CodeReviewGateResult:
    """Compute deterministic review gate from validated output.

    Rules (applied in priority order):
    1. Any blocker finding → blocked
    2. Any major finding → changes_requested
    3. Any checklist item with 'gap' → changes_requested
    4. Any checklist item with 'needs_human_review' → needs_human_review
    5. Only minor/quick_win/observation findings → pass
    6. No findings, checklist pass/not_verifiable → pass
    """
    # Compute max severity
    max_sev = MaxSeverity.none
    max_order = 0
    has_blocker = False
    has_major = False

    for finding in output.findings:
        order = _SEVERITY_ORDER.get(finding.severity, 0)
        if order > max_order:
            max_order = order
            max_sev = _MAX_SEVERITY_MAP.get(finding.severity, MaxSeverity.none)
        if finding.severity == FindingSeverity.blocker:
            has_blocker = True
        if finding.severity == FindingSeverity.major:
            has_major = True

    # Rule 1: blocker
    if has_blocker:
        return CodeReviewGateResult(
            gate=CodeReviewGate.blocked,
            max_severity=max_sev,
            reason="Blocker finding(s) detected. Must be resolved before merge.",
        )

    # Rule 2: major
    if has_major:
        return CodeReviewGateResult(
            gate=CodeReviewGate.changes_requested,
            max_severity=max_sev,
            reason="Major finding(s) detected. Changes requested.",
        )

    # Rule 3 & 4: checklist
    checklist = output.review_checklist
    checklist_values = [
        checklist.correctness,
        checklist.security,
        checklist.tests,
        checklist.maintainability,
        checklist.scope_control,
    ]

    has_gap = any(v == ChecklistStatus.gap for v in checklist_values)
    has_human = any(v == ChecklistStatus.needs_human_review for v in checklist_values)

    if has_gap:
        return CodeReviewGateResult(
            gate=CodeReviewGate.changes_requested,
            max_severity=max_sev,
            reason="Checklist gap(s) detected. Changes requested.",
        )

    if has_human:
        return CodeReviewGateResult(
            gate=CodeReviewGate.needs_human_review,
            max_severity=max_sev,
            reason="Checklist requires human review.",
        )

    # Rules 5 & 6: pass
    return CodeReviewGateResult(
        gate=CodeReviewGate.passed,
        max_severity=max_sev,
        reason="All checks passed. No blockers or major findings.",
    )
