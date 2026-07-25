"""Controlled specialist agent execution dispatcher.

Maps executable action types to existing specialist-agent service functions.
Does not duplicate specialist logic. Does not bypass gates.
"""

import json
import hashlib
from dataclasses import dataclass
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import User


@dataclass
class AgentExecutionResult:
    success: bool
    artifact_type: Optional[str] = None
    artifact_id: Optional[str] = None
    artifact_title: Optional[str] = None
    artifact_status: Optional[str] = None
    error: Optional[str] = None


def _get_provider(agent_type: str):
    """Build the appropriate LLM provider for a specialist agent."""
    if settings.llm_provider == "mock":
        from app.agents.llm_provider import (
            MockPlanningLLMProvider,
            MockDesignLLMProvider,
            MockSecurityReviewLLMProvider,
            MockDevelopmentLLMProvider,
            MockCodeReviewLLMProvider,
            MockTestLLMProvider,
            MockSecurityTestLLMProvider,
            MockDeploymentReadinessLLMProvider,
        )
        providers = {
            "planning_agent": MockPlanningLLMProvider(),
            "design_handoff_agent": MockDesignLLMProvider(),
            "security_design_review_agent": MockSecurityReviewLLMProvider(),
            "development_agent": MockDevelopmentLLMProvider(),
            "code_review_agent": MockCodeReviewLLMProvider(),
            "test_agent": MockTestLLMProvider(),
            "security_test_agent": MockSecurityTestLLMProvider(),
            "deployment_readiness_agent": MockDeploymentReadinessLLMProvider(),
        }
        return providers.get(agent_type)
    else:
        from app.agents.llm_provider import (
            OpenAICompatiblePlanningLLMProvider,
            OpenAICompatibleDesignLLMProvider,
            OpenAICompatibleSecurityReviewLLMProvider,
            OpenAICompatibleDevelopmentLLMProvider,
            OpenAICompatibleCodeReviewLLMProvider,
            OpenAICompatibleTestLLMProvider,
            OpenAICompatibleSecurityTestLLMProvider,
            OpenAICompatibleDeploymentReadinessLLMProvider,
        )
        ctor_kwargs = dict(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )
        providers = {
            "planning_agent": OpenAICompatiblePlanningLLMProvider(**ctor_kwargs),
            "design_handoff_agent": OpenAICompatibleDesignLLMProvider(**ctor_kwargs),
            "security_design_review_agent": OpenAICompatibleSecurityReviewLLMProvider(**ctor_kwargs),
            "development_agent": OpenAICompatibleDevelopmentLLMProvider(**ctor_kwargs),
            "code_review_agent": OpenAICompatibleCodeReviewLLMProvider(**ctor_kwargs),
            "test_agent": OpenAICompatibleTestLLMProvider(**ctor_kwargs),
            "security_test_agent": OpenAICompatibleSecurityTestLLMProvider(**ctor_kwargs),
            "deployment_readiness_agent": OpenAICompatibleDeploymentReadinessLLMProvider(**ctor_kwargs),
        }
        return providers.get(agent_type)


def compute_diff_hash(diff_text: str) -> str:
    """Compute SHA-256 hash of diff text."""
    return hashlib.sha256(diff_text.encode("utf-8")).hexdigest()


async def execute_agent_request(
    action_type: str,
    specialist_agent: str,
    provided_inputs: dict,
    runtime_inputs: dict | None,
    canonical_chain: dict,
    user: User,
    db: AsyncSession,
    project_id: str,
) -> AgentExecutionResult:
    """Execute a specialist agent service call.

    Maps action_type to the correct existing service function.
    Does not duplicate specialist logic. Preserves all existing validation.
    """
    provider = _get_provider(specialist_agent)
    if provider is None:
        return AgentExecutionResult(success=False, error=f"Unknown specialist agent: {specialist_agent}")

    provider_name = settings.llm_provider
    model_name = settings.llm_model
    title = provided_inputs.get("title", "Untitled")

    try:
        if action_type == "generate_planning_draft":
            return await _exec_planning(db, project_id, title, provided_inputs, user, provider, provider_name, model_name)
        elif action_type == "generate_design_artifact":
            return await _exec_design(db, canonical_chain, title, user, provider, provider_name, model_name)
        elif action_type == "generate_security_review":
            return await _exec_security_review(db, canonical_chain, title, user, provider, provider_name, model_name)
        elif action_type == "generate_development_plan":
            return await _exec_development_plan(db, canonical_chain, title, user, provider, provider_name, model_name)
        elif action_type == "generate_code_review":
            return await _exec_code_review(db, canonical_chain, title, runtime_inputs, user, provider, provider_name, model_name)
        elif action_type == "generate_test_plan":
            return await _exec_test_plan(db, canonical_chain, title, runtime_inputs, user, provider, provider_name, model_name)
        elif action_type == "generate_security_test_plan":
            return await _exec_security_test_plan(db, canonical_chain, title, runtime_inputs, user, provider, provider_name, model_name)
        elif action_type == "generate_deployment_readiness":
            return await _exec_deployment_readiness(db, canonical_chain, title, provided_inputs, runtime_inputs, user, provider, provider_name, model_name)
        else:
            return AgentExecutionResult(success=False, error=f"Unsupported action: {action_type}")
    except ValueError as e:
        return AgentExecutionResult(success=False, error=str(e))
    except Exception:
        return AgentExecutionResult(success=False, error="Specialist agent execution failed unexpectedly.")


async def _exec_planning(db, project_id, title, inputs, user, provider, pn, mn):
    from app.planning.service import generate_planning_draft
    idea = inputs.get("idea", "")
    result = await generate_planning_draft(db, project_id, title, idea, user, provider, pn, mn)
    if result is None:
        return AgentExecutionResult(success=False, error="Planning draft generation returned None.")
    return AgentExecutionResult(
        success=True, artifact_type="planning_draft",
        artifact_id=result.id, artifact_title=result.title, artifact_status=result.status,
    )


async def _exec_design(db, chain, title, user, provider, pn, mn):
    from app.design.service import generate_design_artifact
    draft_id = chain.get("planning_draft_id")
    if not draft_id:
        return AgentExecutionResult(success=False, error="No approved planning draft in chain.")
    result = await generate_design_artifact(db, draft_id, title, user, provider, pn, mn)
    if result is None:
        return AgentExecutionResult(success=False, error="Design artifact generation returned None.")
    return AgentExecutionResult(
        success=True, artifact_type="design_artifact",
        artifact_id=result.id, artifact_title=result.title, artifact_status=result.status,
    )


async def _exec_security_review(db, chain, title, user, provider, pn, mn):
    from app.security_reviews.service import generate_security_review
    design_id = chain.get("design_artifact_id")
    if not design_id:
        return AgentExecutionResult(success=False, error="No approved design artifact in chain.")
    result = await generate_security_review(db, design_id, title, user, provider, pn, mn)
    if result is None:
        return AgentExecutionResult(success=False, error="Security review generation returned None.")
    return AgentExecutionResult(
        success=True, artifact_type="security_review_artifact",
        artifact_id=result.id, artifact_title=result.title, artifact_status=result.status,
    )


async def _exec_development_plan(db, chain, title, user, provider, pn, mn):
    from app.development.service import generate_development_plan
    review_id = chain.get("security_review_id")
    if not review_id:
        return AgentExecutionResult(success=False, error="No approved security review in chain.")
    result = await generate_development_plan(db, review_id, title, user, provider, pn, mn)
    if result is None:
        return AgentExecutionResult(success=False, error="Development plan generation returned None.")
    return AgentExecutionResult(
        success=True, artifact_type="development_plan_artifact",
        artifact_id=result.id, artifact_title=result.title, artifact_status=result.status,
    )


async def _exec_code_review(db, chain, title, runtime_inputs, user, provider, pn, mn):
    from app.code_reviews.service import generate_code_review
    plan_id = chain.get("development_plan_id")
    if not plan_id:
        return AgentExecutionResult(success=False, error="No approved development plan in chain.")
    diff_text = (runtime_inputs or {}).get("diff_text", "")
    if not diff_text:
        return AgentExecutionResult(success=False, error="Runtime diff_text is required for code review.")
    result = await generate_code_review(db, plan_id, title, diff_text, user, provider, pn, mn)
    if result is None:
        return AgentExecutionResult(success=False, error="Code review generation returned None.")
    return AgentExecutionResult(
        success=True, artifact_type="code_review_artifact",
        artifact_id=result.id, artifact_title=result.title, artifact_status=result.status,
    )


async def _exec_test_plan(db, chain, title, runtime_inputs, user, provider, pn, mn):
    from app.test_plans.service import generate_test_plan
    review_id = chain.get("code_review_id")
    if not review_id:
        return AgentExecutionResult(success=False, error="No approved code review in chain.")
    diff_text = (runtime_inputs or {}).get("diff_text", "")
    if not diff_text:
        return AgentExecutionResult(success=False, error="Runtime diff_text is required for test plan.")
    result = await generate_test_plan(db, review_id, title, diff_text, user, provider, pn, mn)
    if result is None:
        return AgentExecutionResult(success=False, error="Test plan generation returned None.")
    return AgentExecutionResult(
        success=True, artifact_type="test_plan_artifact",
        artifact_id=result.id, artifact_title=result.title, artifact_status=result.status,
    )


async def _exec_security_test_plan(db, chain, title, runtime_inputs, user, provider, pn, mn):
    from app.security_test_plans.service import generate_security_test_plan
    tp_id = chain.get("test_plan_id")
    if not tp_id:
        return AgentExecutionResult(success=False, error="No approved test plan in chain.")
    diff_text = (runtime_inputs or {}).get("diff_text", "")
    if not diff_text:
        return AgentExecutionResult(success=False, error="Runtime diff_text is required for security test plan.")
    result = await generate_security_test_plan(db, tp_id, title, diff_text, user, provider, pn, mn)
    if result is None:
        return AgentExecutionResult(success=False, error="Security test plan generation returned None.")
    return AgentExecutionResult(
        success=True, artifact_type="security_test_plan_artifact",
        artifact_id=result.id, artifact_title=result.title, artifact_status=result.status,
    )


async def _exec_deployment_readiness(db, chain, title, stored_inputs, runtime_inputs, user, provider, pn, mn):
    from app.deployment_readiness.service import generate_deployment_readiness
    stp_id = chain.get("security_test_plan_id")
    if not stp_id:
        return AgentExecutionResult(success=False, error="No approved security test plan in chain.")
    diff_text = (runtime_inputs or {}).get("diff_text", "")
    if not diff_text:
        return AgentExecutionResult(success=False, error="Runtime diff_text is required for deployment readiness.")
    target_env = stored_inputs.get("target_environment", "unknown")
    release_notes = stored_inputs.get("release_notes", "")
    result = await generate_deployment_readiness(
        db, stp_id, title, target_env, release_notes, diff_text, user, provider, pn, mn,
    )
    if result is None:
        return AgentExecutionResult(success=False, error="Deployment readiness generation returned None.")
    return AgentExecutionResult(
        success=True, artifact_type="deployment_readiness_artifact",
        artifact_id=result.id, artifact_title=result.title, artifact_status=result.status,
    )
