"""Operations health builder."""

from app.orchestration.chain import ProjectArtifactChain
from app.orchestration.gate import evaluate_orchestration_gate
from app.orchestration.state import evaluate_project_sdlc_state


def build_operations_health(chain: ProjectArtifactChain | None) -> dict:
    """Build deterministic health status from project state."""
    if chain is None:
        return {"status": "unknown", "reason_summary": "No project state available."}

    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)

    if gate == "blocked":
        return {"status": "blocked", "reason_summary": "Orchestration gate is blocked."}
    if gate == "needs_human_review":
        return {"status": "needs_human_review", "reason_summary": "Orchestration gate requires human review."}
    if state.current_stage == "release_ready":
        return {"status": "healthy", "reason_summary": "All stages complete, release-ready."}
    if state.lifecycle_status == "in_progress":
        return {"status": "warning", "reason_summary": f"In progress: {state.current_stage}."}

    return {"status": "healthy", "reason_summary": "Project progressing normally."}
