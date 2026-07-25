"""Aggregate metrics builder for agent execution observability."""

from collections import Counter
from typing import Optional

from app.models import AgentExecutionRequest, ExecutionEvent
from app.observability.categories import classify_failure


def build_project_metrics(
    requests: list[AgentExecutionRequest],
    events: list[ExecutionEvent],
) -> dict:
    """Build aggregate observability metrics for a project."""
    total = len(requests)
    statuses = Counter(r.status for r in requests)
    action_types = Counter(r.action_type for r in requests)
    agents = Counter(r.specialist_agent for r in requests)
    stages = Counter(r.target_stage for r in requests)

    # Durations for executed requests
    durations = []
    for r in requests:
        if r.executing_at and (r.executed_at or r.failed_at):
            end = r.executed_at or r.failed_at
            ms = int((end - r.executing_at).total_seconds() * 1000)
            if ms >= 0:
                durations.append(ms)

    avg_dur = int(sum(durations) / len(durations)) if durations else 0
    sorted_dur = sorted(durations)
    median_dur = sorted_dur[len(sorted_dur) // 2] if sorted_dur else 0

    # Failure categories
    failure_cats = Counter()
    for r in requests:
        if r.status == "failed" and r.failure_reason:
            failure_cats[classify_failure(r.failure_reason)] += 1

    # Agent breakdown
    agent_breakdown = _build_agent_breakdown(requests)
    action_breakdown = _build_action_breakdown(requests)

    # Approval wait times
    approval_waits = []
    for r in requests:
        if r.created_at and r.approved_at:
            ms = int((r.approved_at - r.created_at).total_seconds() * 1000)
            if ms >= 0:
                approval_waits.append(ms)

    return {
        "total_requests": total,
        "total_events": len(events),
        "requests_by_action_type": dict(action_types),
        "requests_by_status": dict(statuses),
        "requests_by_specialist_agent": dict(agents),
        "requests_by_stage": dict(stages),
        "success_count": statuses.get("executed", 0),
        "failure_count": statuses.get("failed", 0),
        "cancelled_count": statuses.get("cancelled", 0),
        "stale_count": statuses.get("stale", 0),
        "average_execution_duration_ms": avg_dur,
        "median_execution_duration_ms": median_dur,
        "slowest_actions": _slowest_actions(requests),
        "most_common_failure_categories": dict(failure_cats.most_common(5)),
        "approval_wait_time_ms_average": (
            int(sum(approval_waits) / len(approval_waits)) if approval_waits else 0
        ),
        "stale_rate": round(statuses.get("stale", 0) / total, 3) if total else 0,
        "retry_count": sum(1 for e in events if e.event_type in ("retry_scheduled", "retry_executed")),
        "agent_breakdown": agent_breakdown,
        "action_breakdown": action_breakdown,
    }


def _build_agent_breakdown(requests: list[AgentExecutionRequest]) -> list[dict]:
    agents: dict[str, list[AgentExecutionRequest]] = {}
    for r in requests:
        agents.setdefault(r.specialist_agent, []).append(r)

    result = []
    for agent, reqs in agents.items():
        statuses = Counter(r.status for r in reqs)
        durations = []
        for r in reqs:
            if r.executing_at and (r.executed_at or r.failed_at):
                end = r.executed_at or r.failed_at
                ms = int((end - r.executing_at).total_seconds() * 1000)
                if ms >= 0:
                    durations.append(ms)

        failure_cats = Counter()
        for r in reqs:
            if r.status == "failed" and r.failure_reason:
                failure_cats[classify_failure(r.failure_reason)] += 1

        result.append({
            "specialist_agent": agent,
            "request_count": len(reqs),
            "success_count": statuses.get("executed", 0),
            "failure_count": statuses.get("failed", 0),
            "stale_count": statuses.get("stale", 0),
            "average_duration_ms": int(sum(durations) / len(durations)) if durations else 0,
            "most_common_failure_category": failure_cats.most_common(1)[0][0] if failure_cats else None,
        })
    return result


def _build_action_breakdown(requests: list[AgentExecutionRequest]) -> list[dict]:
    actions: dict[str, list[AgentExecutionRequest]] = {}
    for r in requests:
        actions.setdefault(r.action_type, []).append(r)

    result = []
    for action, reqs in actions.items():
        statuses = Counter(r.status for r in reqs)
        durations = []
        for r in reqs:
            if r.executing_at and (r.executed_at or r.failed_at):
                end = r.executed_at or r.failed_at
                ms = int((end - r.executing_at).total_seconds() * 1000)
                if ms >= 0:
                    durations.append(ms)

        result.append({
            "action_type": action,
            "request_count": len(reqs),
            "success_count": statuses.get("executed", 0),
            "failure_count": statuses.get("failed", 0),
            "average_duration_ms": int(sum(durations) / len(durations)) if durations else 0,
        })
    return result


def _slowest_actions(requests: list[AgentExecutionRequest]) -> list[dict]:
    items = []
    for r in requests:
        if r.executing_at and r.executed_at:
            ms = int((r.executed_at - r.executing_at).total_seconds() * 1000)
            items.append({"action_type": r.action_type, "request_id": r.id, "duration_ms": ms})
    return sorted(items, key=lambda x: x["duration_ms"], reverse=True)[:5]
