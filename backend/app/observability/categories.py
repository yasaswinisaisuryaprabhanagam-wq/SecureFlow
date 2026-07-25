"""Deterministic failure categories for agent execution observability."""

FAILURE_CATEGORIES = {
    "validation_error",
    "stale_request",
    "ownership_error",
    "state_mismatch",
    "missing_input",
    "invalid_diff",
    "hash_mismatch",
    "specialist_service_error",
    "schema_validation_error",
    "parser_error",
    "llm_provider_error",
    "timeout",
    "unknown_safe_failure",
}


def classify_failure(failure_reason: str | None) -> str:
    """Classify a failure reason into a safe deterministic category."""
    if not failure_reason:
        return "unknown_safe_failure"
    reason = failure_reason.lower()
    if "stale" in reason:
        return "stale_request"
    if "missing" in reason and "input" in reason:
        return "missing_input"
    if "missing" in reason and ("runtime" in reason or "diff" in reason):
        return "missing_input"
    if "validation" in reason or "invalid value" in reason:
        return "validation_error"
    if "ownership" in reason or "not found" in reason:
        return "ownership_error"
    if "state" in reason or "mismatch" in reason and "hash" not in reason:
        return "state_mismatch"
    if "hash" in reason and "mismatch" in reason:
        return "hash_mismatch"
    if "diff" in reason and ("invalid" in reason or "parse" in reason):
        return "invalid_diff"
    if "schema" in reason:
        return "schema_validation_error"
    if "parse" in reason:
        return "parser_error"
    if "timeout" in reason or "timed out" in reason:
        return "timeout"
    if "llm" in reason or "provider" in reason:
        return "llm_provider_error"
    if "specialist" in reason or "service" in reason or "agent" in reason:
        return "specialist_service_error"
    return "unknown_safe_failure"
