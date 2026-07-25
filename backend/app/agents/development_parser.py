"""LLM output parser for the Development Agent.

Reuses JSON extraction utilities from the planning parser.
"""

import json

from pydantic import ValidationError

from app.agents.llm_parser import (
    _extract_json_from_fences,
    _extract_outermost_json,
)
from app.agents.development_schemas import DevelopmentAgentOutput


class DevelopmentParseError(Exception):
    """Raised when LLM output cannot be parsed into valid development output."""

    def __init__(self, message: str = "Failed to parse development agent output"):
        self.message = message
        super().__init__(self.message)


def parse_development_agent_output(raw_text: str) -> DevelopmentAgentOutput:
    """Parse raw LLM text into validated DevelopmentAgentOutput.

    Attempts:
    1. Direct JSON parse
    2. Extract from markdown code fences
    3. Extract outermost JSON object from surrounding text

    Raises DevelopmentParseError on failure.
    """
    if not raw_text or not raw_text.strip():
        raise DevelopmentParseError("Empty LLM response")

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
            return DevelopmentAgentOutput.model_validate(data)
        except json.JSONDecodeError:
            last_error = "Invalid JSON structure"
            continue
        except ValidationError as e:
            last_error = f"Schema validation failed: {e.error_count()} error(s)"
            continue

    raise DevelopmentParseError(last_error or "Could not extract valid JSON from LLM output")
