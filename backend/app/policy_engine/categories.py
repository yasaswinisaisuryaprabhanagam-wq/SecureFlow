"""Policy decision categories."""

POLICY_CATEGORIES = {
    "ownership",
    "staleness",
    "state_transition",
    "gate_status",
    "content_safety",
    "prompt_injection",
    "secret_detection",
    "observability_access",
    "artifact_access",
    "execution_safety",
    "policy_override_attempt",
    "unknown_safe_policy_issue",
}

VALID_EFFECTS = {"allow", "deny", "needs_human_review"}

VALID_DECISION_CODES = {
    "allowed",
    "ownership_denied",
    "stale_request",
    "missing_prerequisite",
    "invalid_state_transition",
    "secret_like_input",
    "prompt_injection_like_input",
    "cross_user_access",
    "artifact_not_approved",
    "gate_not_satisfied",
    "payload_invalid",
}
