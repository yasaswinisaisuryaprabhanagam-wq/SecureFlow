"""Deterministic security gate evaluator.

Computes gate result from validated findings and checklist — never trusts LLM output.
"""

from enum import Enum

from app.agents.security_review_schemas import SecurityReviewAgentOutput


class GateResult(str, Enum):
    passed = "pass"
    conditional_pass = "conditional_pass"
    fail = "fail"
    needs_human_review = "needs_human_review"


def evaluate_security_gate(output: SecurityReviewAgentOutput) -> GateResult:
    """Compute deterministic gate result from validated security review output.

    Rules (applied in priority order):
    1. Any blocker finding → fail
    2. Any high finding → fail
    3. Any checklist item with needs_human_review → needs_human_review
    4. Any medium finding → conditional_pass
    5. Only low/info findings or none → pass
    """
    severities = {f.severity.value for f in output.findings}

    # Rule 1 & 2: blocker or high → fail
    if "blocker" in severities or "high" in severities:
        return GateResult.fail

    # Rule 3: checklist needs_human_review
    checklist_items = [
        output.checklist.authentication,
        output.checklist.authorization,
        output.checklist.input_validation,
        output.checklist.data_protection,
        output.checklist.audit_logging,
        output.checklist.privacy,
        output.checklist.secrets_management,
        output.checklist.api_security,
        output.checklist.deployment_security,
        output.checklist.testing,
    ]
    if any(item.status.value == "needs_human_review" for item in checklist_items):
        return GateResult.needs_human_review

    # Rule 4: medium → conditional_pass
    if "medium" in severities:
        return GateResult.conditional_pass

    # Rule 5: only low/info or no findings → pass
    return GateResult.passed
