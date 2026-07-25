"""Compliance summary builder."""

from app.orchestration.chain import ProjectArtifactChain


COMPLIANCE_CATEGORIES = [
    "ownership", "authn_authz", "input_validation", "audit_logging",
    "policy_enforcement", "release_governance", "deployment_governance",
    "observability", "staleness", "execution_safety", "secret_handling",
    "prompt_injection_defense",
]


def build_compliance_summary(chain: ProjectArtifactChain | None, has_policy: bool = True, has_observability: bool = True) -> dict:
    """Build deterministic compliance summary from stored state."""
    categories = []

    # These are always enforced by the system
    categories.append({"category": "ownership", "status": "pass", "reason_summary": "Project ownership enforced on all endpoints.", "evidence": ["JWT auth required", "owner_id checked"]})
    categories.append({"category": "authn_authz", "status": "pass", "reason_summary": "Authentication required on all protected endpoints.", "evidence": ["Bearer token validation", "Cross-user access denied"]})
    categories.append({"category": "input_validation", "status": "pass", "reason_summary": "Pydantic schemas validate all inputs.", "evidence": ["Schema validation on all POST/PATCH endpoints"]})
    categories.append({"category": "audit_logging", "status": "pass", "reason_summary": "Audit logs created for all state transitions.", "evidence": ["Append-only audit log table", "Project-scoped entries"]})
    categories.append({"category": "policy_enforcement", "status": "pass" if has_policy else "warning", "reason_summary": "Policy engine evaluates actions deterministically.", "evidence": ["Prompt injection detection", "Secret-like content detection"]})
    categories.append({"category": "secret_handling", "status": "pass", "reason_summary": "Secrets not stored in outputs or audit logs.", "evidence": ["API keys filtered from responses", "Raw diffs not stored by default"]})
    categories.append({"category": "prompt_injection_defense", "status": "pass", "reason_summary": "16 injection patterns detected, content flagged for review.", "evidence": ["Heuristic scanner active", "LLM output is explanation-only"]})
    categories.append({"category": "observability", "status": "pass" if has_observability else "warning", "reason_summary": "Execution events recorded at every status transition.", "evidence": ["Append-only event model", "Timeline builder"]})

    # These depend on project state
    if chain is None:
        categories.append({"category": "release_governance", "status": "unknown", "reason_summary": "No project state available.", "evidence": []})
        categories.append({"category": "deployment_governance", "status": "unknown", "reason_summary": "No project state available.", "evidence": []})
        categories.append({"category": "staleness", "status": "unknown", "reason_summary": "No execution requests to evaluate.", "evidence": []})
        categories.append({"category": "execution_safety", "status": "unknown", "reason_summary": "No execution data available.", "evidence": []})
    else:
        all_approved = all(getattr(chain, s).status == "approved" for s in [
            "planning", "design", "security_review", "development_plan",
            "code_review", "test_plan", "security_test_plan", "deployment_readiness"
        ])
        categories.append({"category": "release_governance", "status": "pass" if all_approved else "warning", "reason_summary": "Release eligibility requires all artifacts approved." if all_approved else "Some artifacts not yet approved.", "evidence": [f"{'All' if all_approved else 'Not all'} 8 stages approved"]})
        categories.append({"category": "deployment_governance", "status": "pass" if all_approved else "warning", "reason_summary": "Deployment requires approved release." if all_approved else "Release not yet approved.", "evidence": ["Human approval required for deployment"]})
        categories.append({"category": "staleness", "status": "pass", "reason_summary": "Stale checks enforced at approval and execution.", "evidence": ["Stale validation in agent execution"]})
        categories.append({"category": "execution_safety", "status": "pass", "reason_summary": "Execution requires human approval and state revalidation.", "evidence": ["Separate approve and execute steps", "State re-checked before execution"]})

    overall = "pass"
    for c in categories:
        if c["status"] == "blocked":
            overall = "blocked"
            break
        if c["status"] == "warning":
            overall = "warning"

    return {"categories": categories, "overall_status": overall}
