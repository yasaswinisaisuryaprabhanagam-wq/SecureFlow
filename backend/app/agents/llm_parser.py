"""LLM output parser for the Planning Agent."""

import json
import re

from pydantic import ValidationError

from app.agents.planning_schemas import PlanningAgentOutput


class PlanningOutputParseError(Exception):
    """Raised when LLM output cannot be parsed into valid planning output."""

    def __init__(self, message: str = "Failed to parse planning agent output"):
        self.message = message
        super().__init__(self.message)


def _extract_json_from_fences(text: str) -> str | None:
    """Extract JSON from markdown code fences."""
    pattern = r"```(?:json)?\s*\n?(.*?)\n?\s*```"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return None


def _extract_outermost_json(text: str) -> str | None:
    """Attempt to extract the outermost JSON object from text."""
    start = text.find("{")
    if start == -1:
        return None
    # Find matching closing brace
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


def parse_planning_agent_output(raw_text: str) -> PlanningAgentOutput:
    """Parse raw LLM text into validated PlanningAgentOutput.

    Attempts:
    1. Direct JSON parse
    2. Extract from markdown code fences
    3. Extract outermost JSON object from surrounding text

    Raises PlanningOutputParseError on failure.
    """
    if not raw_text or not raw_text.strip():
        raise PlanningOutputParseError("Empty LLM response")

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
            return PlanningAgentOutput.model_validate(data)
        except json.JSONDecodeError:
            last_error = "Invalid JSON structure"
            continue
        except ValidationError as e:
            last_error = f"Schema validation failed: {e.error_count()} error(s)"
            continue

    raise PlanningOutputParseError(last_error or "Could not extract valid JSON from LLM output")
