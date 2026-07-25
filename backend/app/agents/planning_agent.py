"""Planning Agent service — orchestrates prompt building, LLM call, and parsing."""

from app.agents.llm_parser import PlanningOutputParseError, parse_planning_agent_output
from app.agents.llm_provider import PlanningLLMProvider
from app.agents.planning_prompts import (
    PROMPT_VERSION,
    build_planning_system_prompt,
    build_planning_user_prompt,
)
from app.agents.planning_schemas import PlanningAgentOutput


class PlanningAgentResult:
    """Result of a planning agent run."""

    def __init__(
        self,
        success: bool,
        output: PlanningAgentOutput | None = None,
        error_message: str | None = None,
        prompt_version: str = PROMPT_VERSION,
    ):
        self.success = success
        self.output = output
        self.error_message = error_message
        self.prompt_version = prompt_version


async def run_planning_agent(
    provider: PlanningLLMProvider,
    project_name: str,
    project_description: str | None,
    idea: str,
) -> PlanningAgentResult:
    """Run the Planning Agent end-to-end.

    1. Build prompts
    2. Call LLM provider
    3. Parse and validate output
    """
    system_prompt = build_planning_system_prompt()
    user_prompt = build_planning_user_prompt(project_name, project_description, idea)

    try:
        raw_response = await provider.generate_plan(system_prompt, user_prompt)
    except RuntimeError as e:
        return PlanningAgentResult(
            success=False,
            error_message=f"LLM provider error: {str(e)}",
        )

    try:
        output = parse_planning_agent_output(raw_response)
    except PlanningOutputParseError as e:
        return PlanningAgentResult(
            success=False,
            error_message=f"Output parsing failed: {e.message}",
        )

    return PlanningAgentResult(success=True, output=output)
