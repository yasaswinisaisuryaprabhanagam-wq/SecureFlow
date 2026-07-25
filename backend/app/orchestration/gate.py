"""Deterministic orchestration gate evaluator.

Computes the orchestration gate result from the SDLC state.
Does not trust LLM output. Does not modify artifacts.
"""

from app.orchestration.state import ProjectSDLCState


def evaluate_orchestration_gate(state: ProjectSDLCState) -> str:
    """Compute the deterministic orchestration gate result.

    Returns one of: release_ready, needs_human_review, blocked, can_continue.
    """
    if state.current_stage == "release_ready":
        return "release_ready"

    if state.current_stage == "needs_human_review":
        return "needs_human_review"

    if state.ambiguous_stages:
        return "needs_human_review"

    if state.current_stage == "blocked":
        return "blocked"

    if state.lifecycle_status == "blocked":
        return "blocked"

    if state.next_action_type is not None:
        return "can_continue"

    return "blocked"
