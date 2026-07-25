"""Safe summary builders for observability."""


def build_safe_execution_summary(metrics: dict) -> str:
    """Build a safe one-line summary from metrics."""
    total = metrics.get("total_requests", 0)
    success = metrics.get("success_count", 0)
    failed = metrics.get("failure_count", 0)
    stale = metrics.get("stale_count", 0)
    cancelled = metrics.get("cancelled_count", 0)
    avg_ms = metrics.get("average_execution_duration_ms", 0)

    parts = [f"{total} execution request(s)"]
    if success:
        parts.append(f"{success} succeeded")
    if failed:
        parts.append(f"{failed} failed")
    if stale:
        parts.append(f"{stale} stale")
    if cancelled:
        parts.append(f"{cancelled} cancelled")
    if avg_ms:
        parts.append(f"avg duration {avg_ms}ms")

    return ". ".join(parts) + "."


def build_request_debug_notes(requests: list, events: list) -> list[str]:
    """Build safe debug notes from requests and events."""
    notes = []
    for r in requests:
        if r.status == "failed" and r.failure_reason:
            notes.append(f"Request '{r.title}' failed: {r.failure_reason[:200]}")
        if r.status == "stale" and r.stale_reason:
            notes.append(f"Request '{r.title}' stale: {r.stale_reason[:200]}")
    return notes[:20]  # Cap at 20 notes
