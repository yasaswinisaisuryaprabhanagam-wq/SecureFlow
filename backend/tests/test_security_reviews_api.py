"""Tests for security review API endpoints."""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_header, create_user_and_token


@pytest.fixture
async def user_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "secreview@test.com")


@pytest.fixture
async def project_id(client: AsyncClient, user_token: str) -> str:
    resp = await client.post(
        "/api/projects",
        json={"name": "SecReview Project", "description": "For testing security reviews"},
        headers=auth_header(user_token),
    )
    return resp.json()["id"]


@pytest.fixture
async def approved_design_artifact_id(client: AsyncClient, user_token: str, project_id: str) -> str:
    """Generate planning draft → approve → generate design → approve design."""
    # Generate and approve planning draft
    gen_resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json={"title": "Plan", "idea": "Build a feature requiring security review."},
        headers=auth_header(user_token),
    )
    draft_id = gen_resp.json()["id"]
    await client.post(
        f"/api/planning-drafts/{draft_id}/approve",
        headers=auth_header(user_token),
    )
    # Generate and approve design artifact
    design_resp = await client.post(
        f"/api/planning-drafts/{draft_id}/design-artifacts/generate",
        json={"title": "Design"},
        headers=auth_header(user_token),
    )
    artifact_id = design_resp.json()["id"]
    await client.post(
        f"/api/design-artifacts/{artifact_id}/approve",
        headers=auth_header(user_token),
    )
    return artifact_id


@pytest.fixture
async def unapproved_design_artifact_id(client: AsyncClient, user_token: str, project_id: str) -> str:
    """Generate planning draft → approve → generate design (NOT approved)."""
    gen_resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json={"title": "Plan2", "idea": "Another feature for testing unapproved design."},
        headers=auth_header(user_token),
    )
    draft_id = gen_resp.json()["id"]
    await client.post(
        f"/api/planning-drafts/{draft_id}/approve",
        headers=auth_header(user_token),
    )
    design_resp = await client.post(
        f"/api/planning-drafts/{draft_id}/design-artifacts/generate",
        json={"title": "Unapproved Design"},
        headers=auth_header(user_token),
    )
    return design_resp.json()["id"]


# --- Generate ---


@pytest.mark.asyncio
async def test_generate_security_review(
    client: AsyncClient, user_token: str, approved_design_artifact_id: str
):
    resp = await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "MVP Security Review"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "generated"
    assert body["title"] == "MVP Security Review"
    assert body["design_artifact_id"] == approved_design_artifact_id
    assert body["gate_result"] is not None
    assert body["overall_risk"] is not None
    assert body["output"] is not None
    assert "summary" in body["output"]
    assert "findings" in body["output"]
    assert "checklist" in body["output"]
    assert "risk_assessment" in body["output"]


@pytest.mark.asyncio
async def test_generate_stores_deterministic_gate_result(
    client: AsyncClient, user_token: str, approved_design_artifact_id: str
):
    resp = await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "Gate Test"},
        headers=auth_header(user_token),
    )
    body = resp.json()
    # Mock provider has a medium finding → should be conditional_pass
    assert body["gate_result"] == "conditional_pass"
    assert body["overall_risk"] == "medium"


@pytest.mark.asyncio
async def test_generate_from_unapproved_design_fails(
    client: AsyncClient, user_token: str, unapproved_design_artifact_id: str
):
    resp = await client.post(
        f"/api/design-artifacts/{unapproved_design_artifact_id}/security-reviews/generate",
        json={"title": "Should Fail"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 400
    assert "approved" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_generate_from_nonexistent_artifact(client: AsyncClient, user_token: str):
    resp = await client.post(
        "/api/design-artifacts/nonexistent-id/security-reviews/generate",
        json={"title": "Bad"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_generate_without_title_fails(
    client: AsyncClient, user_token: str, approved_design_artifact_id: str
):
    resp = await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": ""},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_generate_without_auth(client: AsyncClient, approved_design_artifact_id: str):
    resp = await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "No Auth"},
    )
    assert resp.status_code in (401, 403)


# --- List ---


@pytest.mark.asyncio
async def test_list_security_reviews(
    client: AsyncClient, user_token: str, project_id: str, approved_design_artifact_id: str
):
    await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "List Test"},
        headers=auth_header(user_token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/security-reviews",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) >= 1
    assert items[0]["gate_result"] is not None


# --- Get ---


@pytest.mark.asyncio
async def test_get_security_review(
    client: AsyncClient, user_token: str, approved_design_artifact_id: str
):
    gen_resp = await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "Get Test"},
        headers=auth_header(user_token),
    )
    review_id = gen_resp.json()["id"]
    resp = await client.get(
        f"/api/security-reviews/{review_id}",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    assert resp.json()["id"] == review_id
    assert resp.json()["output"] is not None


# --- Approve ---


@pytest.mark.asyncio
async def test_approve_security_review(
    client: AsyncClient, user_token: str, approved_design_artifact_id: str
):
    gen_resp = await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "Approve Test"},
        headers=auth_header(user_token),
    )
    review_id = gen_resp.json()["id"]
    # Mock gives conditional_pass which can be approved
    resp = await client.post(
        f"/api/security-reviews/{review_id}/approve",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"
    assert resp.json()["approved_at"] is not None


@pytest.mark.asyncio
async def test_cannot_approve_fail_gate_review(
    client: AsyncClient, user_token: str, approved_design_artifact_id: str, monkeypatch
):
    """A review with gate_result='fail' cannot be approved."""
    # Monkeypatch mock to produce a high finding
    import json as json_module
    from app.agents.security_review_schemas import (
        ChecklistItem, Finding, ReviewScope, RiskAssessment,
        SecurityChecklist, SecurityReviewAgentOutput, SecurityTestPlan,
    )

    class HighFindingProvider:
        async def generate_security_review(self, system_prompt: str, user_prompt: str) -> str:
            item = ChecklistItem(status="pass", notes=[])
            output = SecurityReviewAgentOutput(
                summary="Critical issues found",
                review_scope=ReviewScope(),
                risk_assessment=RiskAssessment(overall_risk="high", rationale="High risk finding"),
                findings=[Finding(
                    id="SEC-001", title="Critical Auth Bypass", category="authentication",
                    severity="high", affected_area="Auth", evidence="No auth on endpoint",
                    risk="Full access bypass", recommendation="Add auth",
                )],
                checklist=SecurityChecklist(
                    authentication=item, authorization=item, input_validation=item,
                    data_protection=item, audit_logging=item, privacy=item,
                    secrets_management=item, api_security=item, deployment_security=item,
                    testing=item,
                ),
                required_before_development=[],
                recommended_before_deployment=[],
                security_test_plan=SecurityTestPlan(),
                open_questions=[],
                human_review_notes=[],
            )
            return json_module.dumps(output.model_dump(), indent=2)

    from app.security_reviews import router as sr_router_module
    monkeypatch.setattr(sr_router_module, "_get_security_review_provider", lambda: HighFindingProvider())

    gen_resp = await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "Fail Gate Test"},
        headers=auth_header(user_token),
    )
    assert gen_resp.status_code == 201
    body = gen_resp.json()
    assert body["gate_result"] == "fail"

    # Try to approve — should be blocked
    resp = await client.post(
        f"/api/security-reviews/{body['id']}/approve",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 400
    assert "fail" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_approve_already_approved_fails(
    client: AsyncClient, user_token: str, approved_design_artifact_id: str
):
    gen_resp = await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "Double Approve"},
        headers=auth_header(user_token),
    )
    review_id = gen_resp.json()["id"]
    await client.post(f"/api/security-reviews/{review_id}/approve", headers=auth_header(user_token))
    resp = await client.post(f"/api/security-reviews/{review_id}/approve", headers=auth_header(user_token))
    assert resp.status_code == 400


# --- Reject ---


@pytest.mark.asyncio
async def test_reject_security_review(
    client: AsyncClient, user_token: str, approved_design_artifact_id: str
):
    gen_resp = await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "Reject Test"},
        headers=auth_header(user_token),
    )
    review_id = gen_resp.json()["id"]
    resp = await client.post(
        f"/api/security-reviews/{review_id}/reject",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "rejected"
    assert resp.json()["rejected_at"] is not None


# --- No API key leak ---


@pytest.mark.asyncio
async def test_no_api_key_in_response(
    client: AsyncClient, user_token: str, approved_design_artifact_id: str
):
    resp = await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "Key Leak Test"},
        headers=auth_header(user_token),
    )
    body_text = str(resp.json())
    assert "change-me" not in body_text
    assert "LLM_API_KEY" not in body_text
    assert "JWT_SECRET_KEY" not in body_text


# --- LLM failure ---


@pytest.mark.asyncio
async def test_generate_with_bad_provider(
    client: AsyncClient, user_token: str, approved_design_artifact_id: str, monkeypatch
):
    class BadProvider:
        async def generate_security_review(self, system_prompt: str, user_prompt: str) -> str:
            raise RuntimeError("LLM is down")

    from app.security_reviews import router as sr_router_module
    monkeypatch.setattr(sr_router_module, "_get_security_review_provider", lambda: BadProvider())

    resp = await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "Bad LLM"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "failed"
    assert body["error_message"] is not None


# --- Audit ---


@pytest.mark.asyncio
async def test_audit_log_on_generation(
    client: AsyncClient, user_token: str, project_id: str, approved_design_artifact_id: str
):
    await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "Audit Gen"},
        headers=auth_header(user_token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/audit",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    entity_types = [log["entity_type"] for log in resp.json()]
    assert "security_review" in entity_types


@pytest.mark.asyncio
async def test_audit_log_on_approval(
    client: AsyncClient, user_token: str, project_id: str, approved_design_artifact_id: str
):
    gen_resp = await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "Audit Approve"},
        headers=auth_header(user_token),
    )
    review_id = gen_resp.json()["id"]
    await client.post(f"/api/security-reviews/{review_id}/approve", headers=auth_header(user_token))
    resp = await client.get(f"/api/projects/{project_id}/audit", headers=auth_header(user_token))
    actions = [log["action"] for log in resp.json()]
    assert "approved" in actions


@pytest.mark.asyncio
async def test_audit_log_on_rejection(
    client: AsyncClient, user_token: str, project_id: str, approved_design_artifact_id: str
):
    gen_resp = await client.post(
        f"/api/design-artifacts/{approved_design_artifact_id}/security-reviews/generate",
        json={"title": "Audit Reject"},
        headers=auth_header(user_token),
    )
    review_id = gen_resp.json()["id"]
    await client.post(f"/api/security-reviews/{review_id}/reject", headers=auth_header(user_token))
    resp = await client.get(f"/api/projects/{project_id}/audit", headers=auth_header(user_token))
    actions = [log["action"] for log in resp.json()]
    assert "rejected" in actions
