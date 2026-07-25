"""Deterministic policy rules.

All policy decisions are made here. LLM cannot override these.
"""

from dataclasses import dataclass, field
from typing import Optional

from app.policy_engine.context import PolicyContext


@dataclass
class PolicyBlocker:
    code: str
    message: str
    category: str


@dataclass
class PolicyWarning:
    code: str
    message: str
    category: str


@dataclass
class PolicyDecisionResult:
    effect: str  # allow | deny | needs_human_review
    decision_code: str
    reason_summary: str
    blockers: list[PolicyBlocker] = field(default_factory=list)
    warnings: list[PolicyWarning] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)


def evaluate_policy(context: PolicyContext) -> PolicyDecisionResult:
    """Run all policy rule groups and return a single decision."""
    # 1. Access policy (ownership)
    access = evaluate_access_policy(context)
    if access.effect == "deny":
        return access

    # 2. Mutation policy (state transitions, staleness, prerequisites)
    mutation = evaluate_mutation_policy(context)
    if mutation.effect == "deny":
        return mutation

    # 3. Content policy (injection, secrets)
    content = evaluate_content_policy(context)
    if content.effect != "allow":
        return content

    # Merge warnings from all checks
    all_warnings = access.warnings + mutation.warnings + content.warnings
    return PolicyDecisionResult(
        effect="allow",
        decision_code="allowed",
        reason_summary="All policy checks passed.",
        warnings=all_warnings,
        recommendations=_build_recommendations(context),
    )


def evaluate_access_policy(context: PolicyContext) -> PolicyDecisionResult:
    """Check ownership and cross-user access."""
    blockers = []

    if not context.project_owned:
        blockers.append(PolicyBlocker(
            code="ownership_denied",
            message="User does not own this project.",
            category="ownership",
        ))

    if context.actor_user_id != context.owner_id and not context.project_owned:
        blockers.append(PolicyBlocker(
            code="cross_user_access",
            message="Cross-user access is not permitted.",
            category="ownership",
        ))

    if blockers:
        return PolicyDecisionResult(
            effect="deny",
            decision_code=blockers[0].code,
            reason_summary=blockers[0].message,
            blockers=blockers,
        )

    return PolicyDecisionResult(
        effect="allow",
        decision_code="allowed",
        reason_summary="Access policy passed.",
    )


def evaluate_mutation_policy(context: PolicyContext) -> PolicyDecisionResult:
    """Check state transitions, staleness, prerequisites, gates."""
    blockers = []
    warnings = []

    if context.is_stale:
        blockers.append(PolicyBlocker(
            code="stale_request",
            message=f"Request is stale: {(context.stale_reason or 'state changed')[:200]}",
            category="staleness",
        ))

    if not context.upstream_approved and context.missing_prerequisites:
        blockers.append(PolicyBlocker(
            code="missing_prerequisite",
            message=f"Missing prerequisites: {', '.join(context.missing_prerequisites[:5])}",
            category="state_transition",
        ))

    if context.lifecycle_status == "blocked":
        blockers.append(PolicyBlocker(
            code="invalid_state_transition",
            message="Project lifecycle is blocked.",
            category="state_transition",
        ))

    if context.gate_result == "blocked":
        blockers.append(PolicyBlocker(
            code="gate_not_satisfied",
            message="A required gate is not satisfied.",
            category="gate_status",
        ))

    if context.gate_result == "needs_human_review":
        warnings.append(PolicyWarning(
            code="gate_needs_review",
            message="Gate requires human review.",
            category="gate_status",
        ))

    if blockers:
        return PolicyDecisionResult(
            effect="deny",
            decision_code=blockers[0].code,
            reason_summary=blockers[0].message,
            blockers=blockers,
            warnings=warnings,
        )

    return PolicyDecisionResult(
        effect="allow",
        decision_code="allowed",
        reason_summary="Mutation policy passed.",
        warnings=warnings,
    )


def evaluate_content_policy(context: PolicyContext) -> PolicyDecisionResult:
    """Check for prompt injection and secret-like content."""
    blockers = []
    warnings = []

    if context.injection_findings:
        blockers.append(PolicyBlocker(
            code="prompt_injection_like_input",
            message="Payload contains text that resembles prompt injection instructions.",
            category="prompt_injection",
        ))

    if context.secret_findings:
        blockers.append(PolicyBlocker(
            code="secret_like_input",
            message="Payload contains text that resembles a secret or credential.",
            category="secret_detection",
        ))

    if blockers:
        return PolicyDecisionResult(
            effect="needs_human_review",
            decision_code=blockers[0].code,
            reason_summary="Content safety check flagged the payload for human review.",
            blockers=blockers,
            warnings=warnings,
            recommendations=["Review the flagged content before proceeding."],
        )

    return PolicyDecisionResult(
        effect="allow",
        decision_code="allowed",
        reason_summary="Content policy passed.",
    )


def _build_recommendations(context: PolicyContext) -> list[str]:
    recs = []
    if context.gate_result == "needs_human_review":
        recs.append("Resolve the gate requiring human review before proceeding.")
    if not context.upstream_approved and not context.missing_prerequisites:
        recs.append("Verify upstream artifact approvals.")
    return recs
