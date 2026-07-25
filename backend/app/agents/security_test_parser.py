"""LLM output parser for the Security Test Agent."""

import json

from pydantic import ValidationError

from app.agents.llm_parser import _extract_json_from_fences, _extract_outermost_json
from app.agents.security_test_schemas import SecurityTestAgentOutput


class SecurityTestAgentParseError(Exception):
    """Raised when the Security Test Agent output cannot be parsed."""

    def __init__(self, message: str = "Failed to parse security test agent output"):
        self.message = message
        super().__init__(self.message)


def parse_security_test_agent_output(raw_text: str) -> SecurityTestAgentOutput:
    """Parse raw LLM text into a validated SecurityTestAgentOutput.

    Tries:
    1. Direct JSON parse
    2. JSON inside code fences
    3. Outermost JSON object extraction
    """
    if not raw_text or not raw_text.strip():
        raise SecurityTestAgentParseError("Empty LLM response")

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
            return SecurityTestAgentOutput.model_validate(data)
        except json.JSONDecodeError:
            last_error = "Invalid JSON structure"
            continue
        except ValidationError as e:
            last_error = f"Schema validation failed: {e.error_count()} error(s)"
            continue

    raise SecurityTestAgentParseError(
        last_error or "Could not extract valid JSON from LLM output"
    )
