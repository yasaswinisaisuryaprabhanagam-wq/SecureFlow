"""LLM output parser for the Orchestrator Agent."""

import json

from pydantic import ValidationError

from app.agents.llm_parser import _extract_json_from_fences, _extract_outermost_json
from app.agents.orchestrator_schemas import OrchestratorGuidanceOutput


class OrchestratorAgentParseError(Exception):
    """Raised when the Orchestrator Agent output cannot be parsed."""

    def __init__(self, message: str = "Failed to parse orchestrator agent output"):
        self.message = message
        super().__init__(self.message)


def parse_orchestrator_agent_output(raw_text: str) -> OrchestratorGuidanceOutput:
    """Parse raw LLM text into a validated OrchestratorGuidanceOutput.

    Tries:
    1. Direct JSON parse
    2. JSON inside code fences
    3. Outermost JSON object extraction
    """
    if not raw_text or not raw_text.strip():
        raise OrchestratorAgentParseError("Empty LLM response")

    candidates = [
        raw_text.strip(),
        _extract_json_from_fences(raw_text),
        _extract_outermost_json(raw_text),
    ]

    last_error = ""
    for candidate in candidates:
        if candidate is None:
            continue
        try:
            data = json.loads(candidate)
            return OrchestratorGuidanceOutput.model_validate(data)
        except json.JSONDecodeError:
            last_error = "Invalid JSON structure"
            continue
        except ValidationError as e:
            last_error = f"Schema validation failed: {e.error_count()} error(s)"
            continue

    raise OrchestratorAgentParseError(
        last_error or "Could not extract valid JSON from LLM output"
    )


def get_fallback_guidance() -> OrchestratorGuidanceOutput:
    """Return safe deterministic fallback guidance when LLM fails."""
    return OrchestratorGuidanceOutput(
        human_guidance={
            "plain_language_status": "LLM guidance unavailable. Refer to the deterministic state above.",
            "why_this_is_next": "The deterministic evaluator has computed the next action based on artifact chain analysis.",
            "what_not_to_skip": ["Do not skip security reviews.", "Do not skip code review gates."],
            "questions_for_human": [],
        },
        risk_summary={
            "overall_risk": "unknown",
            "risk_drivers": ["LLM guidance was not available."],
            "risk_reduction_next_steps": ["Complete the next recommended action."],
        },
        security_summary={
            "security_gates_satisfied": [],
            "security_gates_pending": [],
            "security_blockers": [],
            "audit_notes": ["LLM guidance fallback was used."],
        },
        open_questions=[],
    )
