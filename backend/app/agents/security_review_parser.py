"""LLM output parser for the Security Design Review Agent.

Reuses JSON extraction utilities from the planning parser.
"""

import json

from pydantic import ValidationError

from app.agents.llm_parser import (
    _extract_json_from_fences,
    _extract_outermost_json,
)
from app.agents.security_review_schemas import SecurityReviewAgentOutput


class SecurityReviewParseError(Exception):
    """Raised when LLM output cannot be parsed into valid security review output."""

    def __init__(self, message: str = "Failed to parse security review agent output"):
        self.message = message
        super().__init__(self.message)


def parse_security_review_agent_output(raw_text: str) -> SecurityReviewAgentOutput:
    """Parse raw LLM text into validated SecurityReviewAgentOutput.

    Attempts:
    1. Direct JSON parse
    2. Extract from markdown code fences
    3. Extract outermost JSON object from surrounding text

    Raises SecurityReviewParseError on failure.
    """
    if not raw_text or not raw_text.strip():
        raise SecurityReviewParseError("Empty LLM response")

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
            return SecurityReviewAgentOutput.model_validate(data)
        except json.JSONDecodeError:
            last_error = "Invalid JSON structure"
            continue
        except ValidationError as e:
            last_error = f"Schema validation failed: {e.error_count()} error(s)"
            continue

    raise SecurityReviewParseError(last_error or "Could not extract valid JSON from LLM output")
