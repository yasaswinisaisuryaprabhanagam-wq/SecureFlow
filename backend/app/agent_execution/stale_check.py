"""Stale request detection for agent execution requests."""

from dataclasses import dataclass
from typing import Optional

from app.orchestration.state import ProjectSDLCState


@dataclass
class StaleCheckResult:
    is_stale: bool
    reason: Optional[str] = None


def check_execution_request_staleness(
    request_action_type: str,
    request_deterministic_state_json: str | None,
    current_state: ProjectSDLCState,
    current_gate: str,
) -> StaleCheckResult:
    """Check if an execution request is stale relative to current SDLC state.

    A request is stale when:
    1. Current next executable action no longer matches the request action.
    2. Project entered needs_human_review.
    3. Project entered blocked.
    4. A required gate changed.
    """
    if current_state.lifecycle_status == "blocked":
        return StaleCheckResult(
            is_stale=True,
            reason="Project is currently blocked.",
        )

    if current_state.lifecycle_status == "needs_human_review":
        return StaleCheckResult(
            is_stale=True,
            reason="Project requires human review to resolve ambiguity.",
        )

    if current_gate == "blocked":
        return StaleCheckResult(
            is_stale=True,
            reason="Orchestration gate is blocked.",
        )

    if current_gate == "needs_human_review":
        return StaleCheckResult(
            is_stale=True,
            reason="Orchestration gate requires human review.",
        )

    if current_state.next_action_type != request_action_type:
        return StaleCheckResult(
            is_stale=True,
            reason=(
                f"Current next action is '{current_state.next_action_type}', "
                f"but request is for '{request_action_type}'."
            ),
        )

    return StaleCheckResult(is_stale=False)
