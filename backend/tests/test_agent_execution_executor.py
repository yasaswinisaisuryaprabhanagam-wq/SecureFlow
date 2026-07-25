"""Tests for agent execution dispatcher."""

import pytest
from unittest.mock import AsyncMock, patch

from app.agent_execution.executor import execute_agent_request, AgentExecutionResult
from app.agent_execution.input_requirements import EXECUTABLE_ACTIONS

pytestmark = pytest.mark.asyncio


@pytest.fixture
def mock_db():
    return AsyncMock()


@pytest.fixture
def mock_user():
    u = AsyncMock()
    u.id = "user-1"
    return u


_CHAIN = {
    "planning_draft_id": "pd-1",
    "design_artifact_id": "da-1",
    "security_review_id": "sr-1",
    "development_plan_id": "dp-1",
    "code_review_id": "cr-1",
    "test_plan_id": "tp-1",
    "security_test_plan_id": "stp-1",
    "deployment_readiness_id": None,
}


async def test_planning_execution_calls_planning_service(mock_db, mock_user):
    with patch("app.agent_execution.executor._get_provider") as mp:
        mp.return_value = AsyncMock()
        with patch("app.planning.service.generate_planning_draft") as ms:
            ms.return_value = AsyncMock(id="r1", title="T", status="generated")
            result = await execute_agent_request(
                "generate_planning_draft", "planning_agent",
                {"title": "T", "idea": "I"}, None, _CHAIN, mock_user, mock_db, "p1",
            )
            assert result.success is True
            assert result.artifact_type == "planning_draft"
            ms.assert_called_once()


async def test_design_execution_calls_design_service(mock_db, mock_user):
    with patch("app.agent_execution.executor._get_provider") as mp:
        mp.return_value = AsyncMock()
        with patch("app.design.service.generate_design_artifact") as ms:
            ms.return_value = AsyncMock(id="r2", title="D", status="generated")
            result = await execute_agent_request(
                "generate_design_artifact", "design_handoff_agent",
                {"title": "D"}, None, _CHAIN, mock_user, mock_db, "p1",
            )
            assert result.success is True
            assert result.artifact_type == "design_artifact"


async def test_security_review_execution(mock_db, mock_user):
    with patch("app.agent_execution.executor._get_provider") as mp:
        mp.return_value = AsyncMock()
        with patch("app.security_reviews.service.generate_security_review") as ms:
            ms.return_value = AsyncMock(id="r3", title="SR", status="generated")
            result = await execute_agent_request(
                "generate_security_review", "security_design_review_agent",
                {"title": "SR"}, None, _CHAIN, mock_user, mock_db, "p1",
            )
            assert result.success is True
            assert result.artifact_type == "security_review_artifact"


async def test_development_plan_execution(mock_db, mock_user):
    with patch("app.agent_execution.executor._get_provider") as mp:
        mp.return_value = AsyncMock()
        with patch("app.development.service.generate_development_plan") as ms:
            ms.return_value = AsyncMock(id="r4", title="DP", status="generated")
            result = await execute_agent_request(
                "generate_development_plan", "development_agent",
                {"title": "DP"}, None, _CHAIN, mock_user, mock_db, "p1",
            )
            assert result.success is True
            assert result.artifact_type == "development_plan_artifact"


async def test_code_review_execution(mock_db, mock_user):
    with patch("app.agent_execution.executor._get_provider") as mp:
        mp.return_value = AsyncMock()
        with patch("app.code_reviews.service.generate_code_review") as ms:
            ms.return_value = AsyncMock(id="r5", title="CR", status="generated")
            result = await execute_agent_request(
                "generate_code_review", "code_review_agent",
                {"title": "CR"}, {"diff_text": "diff --git a/f.py b/f.py\n+pass"},
                _CHAIN, mock_user, mock_db, "p1",
            )
            assert result.success is True
            assert result.artifact_type == "code_review_artifact"


async def test_test_plan_execution(mock_db, mock_user):
    with patch("app.agent_execution.executor._get_provider") as mp:
        mp.return_value = AsyncMock()
        with patch("app.test_plans.service.generate_test_plan") as ms:
            ms.return_value = AsyncMock(id="r6", title="TP", status="generated")
            result = await execute_agent_request(
                "generate_test_plan", "test_agent",
                {"title": "TP"}, {"diff_text": "diff"},
                _CHAIN, mock_user, mock_db, "p1",
            )
            assert result.success is True
            assert result.artifact_type == "test_plan_artifact"


async def test_security_test_execution(mock_db, mock_user):
    with patch("app.agent_execution.executor._get_provider") as mp:
        mp.return_value = AsyncMock()
        with patch("app.security_test_plans.service.generate_security_test_plan") as ms:
            ms.return_value = AsyncMock(id="r7", title="STP", status="generated")
            result = await execute_agent_request(
                "generate_security_test_plan", "security_test_agent",
                {"title": "STP"}, {"diff_text": "diff"},
                _CHAIN, mock_user, mock_db, "p1",
            )
            assert result.success is True
            assert result.artifact_type == "security_test_plan_artifact"


async def test_deployment_readiness_execution(mock_db, mock_user):
    with patch("app.agent_execution.executor._get_provider") as mp:
        mp.return_value = AsyncMock()
        with patch("app.deployment_readiness.service.generate_deployment_readiness") as ms:
            ms.return_value = AsyncMock(id="r8", title="DR", status="generated")
            result = await execute_agent_request(
                "generate_deployment_readiness", "deployment_readiness_agent",
                {"title": "DR", "target_environment": "local", "release_notes": ""},
                {"diff_text": "diff"}, _CHAIN, mock_user, mock_db, "p1",
            )
            assert result.success is True
            assert result.artifact_type == "deployment_readiness_artifact"


async def test_execution_links_result_artifact(mock_db, mock_user):
    with patch("app.agent_execution.executor._get_provider") as mp:
        mp.return_value = AsyncMock()
        with patch("app.planning.service.generate_planning_draft") as ms:
            ms.return_value = AsyncMock(id="linked-id", title="T", status="generated")
            result = await execute_agent_request(
                "generate_planning_draft", "planning_agent",
                {"title": "T", "idea": "I"}, None, _CHAIN, mock_user, mock_db, "p1",
            )
            assert result.artifact_id == "linked-id"


async def test_failed_execution_marks_failed(mock_db, mock_user):
    with patch("app.agent_execution.executor._get_provider") as mp:
        mp.return_value = AsyncMock()
        with patch("app.planning.service.generate_planning_draft") as ms:
            ms.side_effect = ValueError("Upstream not found")
            result = await execute_agent_request(
                "generate_planning_draft", "planning_agent",
                {"title": "T", "idea": "I"}, None, _CHAIN, mock_user, mock_db, "p1",
            )
            assert result.success is False
            assert "Upstream not found" in result.error


async def test_execution_does_not_approve_artifact(mock_db, mock_user):
    with patch("app.agent_execution.executor._get_provider") as mp:
        mp.return_value = AsyncMock()
        with patch("app.planning.service.generate_planning_draft") as ms:
            ms.return_value = AsyncMock(id="r1", title="T", status="generated")
            result = await execute_agent_request(
                "generate_planning_draft", "planning_agent",
                {"title": "T", "idea": "I"}, None, _CHAIN, mock_user, mock_db, "p1",
            )
            assert result.artifact_status == "generated"


async def test_unsupported_action_fails(mock_db, mock_user):
    result = await execute_agent_request(
        "approve_or_reject_planning_draft", "planning_agent",
        {}, None, _CHAIN, mock_user, mock_db, "p1",
    )
    assert result.success is False
    assert "Unsupported" in result.error or "Unknown" in result.error
