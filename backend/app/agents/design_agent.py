"""Design Handoff Agent service — orchestrates prompt building, LLM call, and parsing."""

import json
from typing import Protocol

from app.agents.design_parser import DesignOutputParseError, parse_design_agent_output
from app.agents.design_prompts import (
    DESIGN_PROMPT_VERSION,
    build_design_system_prompt,
    build_design_user_prompt,
)
from app.agents.design_schemas import DesignAgentOutput


class DesignLLMProvider(Protocol):
    """Protocol for Design Agent LLM providers."""

    async def generate_design(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a design response. Returns raw text."""
        ...


class DesignAgentResult:
    """Result of a design agent run."""

    def __init__(
        self,
        success: bool,
        output: DesignAgentOutput | None = None,
        error_message: str | None = None,
        prompt_version: str = DESIGN_PROMPT_VERSION,
    ):
        self.success = success
        self.output = output
        self.error_message = error_message
        self.prompt_version = prompt_version


async def run_design_agent(
    provider: DesignLLMProvider,
    project_name: str,
    project_description: str | None,
    planning_output: dict,
) -> DesignAgentResult:
    """Run the Design Handoff Agent end-to-end."""
    system_prompt = build_design_system_prompt()
    user_prompt = build_design_user_prompt(project_name, project_description, planning_output)

    try:
        raw_response = await provider.generate_design(system_prompt, user_prompt)
    except RuntimeError as e:
        return DesignAgentResult(
            success=False,
            error_message=f"LLM provider error: {str(e)}",
        )

    try:
        output = parse_design_agent_output(raw_response)
    except DesignOutputParseError as e:
        return DesignAgentResult(
            success=False,
            error_message=f"Output parsing failed: {e.message}",
        )

    return DesignAgentResult(success=True, output=output)
