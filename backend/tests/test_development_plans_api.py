"""Tests for development plan API endpoints."""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_header, create_user_and_token


@pytest.fixture
async def user_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "devplan@test.com")


@pytest.fixture
async def project_id(client: AsyncClient, user_token: str) -> str:
    resp = await client.post(
        "/api/projects",
        json={"name": "DevPlan Project", "description": "For testing development plans"},
        headers=auth_header(user_token),
    )
    return resp.json()["id"]


@pytest.fixture
async def approved_security_review_id(
    client: AsyncClient, user_token: str, project_id: str
) -> str:
    """Planning → approve → Design → approve → Security Review → approve."""
    # Planning
    gen = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json={"title": "Plan", "idea": "Feature for dev plan testing."},
        headers=auth_header(user_token),
    )
    draft_id = gen.json()["id"]
    await client.post(f"/api/planning-drafts/{draft_id}/approve", headers=auth_header(user_token))

    # Design
    design = await client.post(
        f"/api/planning-drafts/{draft_id}/design-artifacts/generate",
        json={"title": "Design"},
        headers=auth_header(user_token),
    )
    artifact_id = design.json()["id"]
    await client.post(f"/api/design-artifacts/{artifact_id}/approve", headers=auth_header(user_token))

    # Security Review
    review = await client.post(
        f"/api/design-artifacts/{artifact_id}/security-reviews/generate",
        json={"title": "Security Review"},
        headers=auth_header(user_token),
    )
    review_id = review.json()["id"]
    await client.post(f"/api/security-reviews/{review_id}/approve", headers=auth_header(user_token))
    return review_id


@pytest.fixture
async def unapproved_security_review_id(
    client: AsyncClient, user_token: str, project_id: str
) -> str:
    """Full chain but security review NOT approved."""
    gen = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json={"title": "Plan2", "idea": "Another feature."},
        headers=auth_header(user_token),
    )
    draft_id = gen.json()["id"]
    await client.post(f"/api/planning-drafts/{draft_id}/approve", headers=auth_header(user_token))

    design = await client.post(
        f"/api/planning-drafts/{draft_id}/design-artifacts/generate",
        json={"title": "Design2"},
        headers=auth_header(user_token),
    )
    artifact_id = design.json()["id"]
    await client.post(f"/api/design-artifacts/{artifact_id}/approve", headers=auth_header(user_token))

    review = await client.post(
        f"/api/design-artifacts/{artifact_id}/security-reviews/generate",
        json={"title": "Unapproved Review"},
        headers=auth_header(user_token),
    )
    return review.json()["id"]


# --- Generate ---


@pytest.mark.asyncio
async def test_generate_development_plan(
    client: AsyncClient, user_token: str, approved_security_review_id: str
):
    resp = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": "MVP Dev Plan"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "generated"
    assert body["title"] == "MVP Dev Plan"
    assert body["security_review_id"] == approved_security_review_id
    assert body["readiness_result"] is not None
    assert body["security_gate_result"] is not None
    assert body["output"] is not None
    assert "summary" in body["output"]
    assert "work_breakdown" in body["output"]
    assert "file_change_plan" in body["output"]
    assert "implementation_sequence" in body["output"]


@pytest.mark.asyncio
async def test_generate_stores_deterministic_readiness(
    client: AsyncClient, user_token: str, approved_security_review_id: str
):
    resp = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": "Readiness Test"},
        headers=auth_header(user_token),
    )
    body = resp.json()
    # Mock security review has conditional_pass gate → conditional_ready
    assert body["readiness_result"] == "conditional_ready"
    assert body["security_gate_result"] == "conditional_pass"


@pytest.mark.asyncio
async def test_generate_from_unapproved_review_fails(
    client: AsyncClient, user_token: str, unapproved_security_review_id: str
):
    resp = await client.post(
        f"/api/security-reviews/{unapproved_security_review_id}/development-plans/generate",
        json={"title": "Should Fail"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 400
    assert "approved" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_generate_from_nonexistent_review(client: AsyncClient, user_token: str):
    resp = await client.post(
        "/api/security-reviews/nonexistent-id/development-plans/generate",
        json={"title": "Bad"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_generate_without_title_fails(
    client: AsyncClient, user_token: str, approved_security_review_id: str
):
    resp = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": ""},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_generate_without_auth(client: AsyncClient, approved_security_review_id: str):
    resp = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": "No Auth"},
    )
    assert resp.status_code in (401, 403)


# --- List ---


@pytest.mark.asyncio
async def test_list_development_plans(
    client: AsyncClient, user_token: str, project_id: str, approved_security_review_id: str
):
    await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": "List Test"},
        headers=auth_header(user_token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/development-plans",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) >= 1
    assert items[0]["readiness_result"] is not None


# --- Get ---


@pytest.mark.asyncio
async def test_get_development_plan(
    client: AsyncClient, user_token: str, approved_security_review_id: str
):
    gen = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": "Get Test"},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    resp = await client.get(
        f"/api/development-plans/{plan_id}",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    assert resp.json()["id"] == plan_id
    assert resp.json()["output"] is not None


# --- Approve ---


@pytest.mark.asyncio
async def test_approve_development_plan(
    client: AsyncClient, user_token: str, approved_security_review_id: str
):
    gen = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": "Approve Test"},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    resp = await client.post(
        f"/api/development-plans/{plan_id}/approve",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"
    assert resp.json()["approved_at"] is not None


@pytest.mark.asyncio
async def test_approve_already_approved_fails(
    client: AsyncClient, user_token: str, approved_security_review_id: str
):
    gen = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": "Double Approve"},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    await client.post(f"/api/development-plans/{plan_id}/approve", headers=auth_header(user_token))
    resp = await client.post(f"/api/development-plans/{plan_id}/approve", headers=auth_header(user_token))
    assert resp.status_code == 400


# --- Reject ---


@pytest.mark.asyncio
async def test_reject_development_plan(
    client: AsyncClient, user_token: str, approved_security_review_id: str
):
    gen = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": "Reject Test"},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    resp = await client.post(
        f"/api/development-plans/{plan_id}/reject",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "rejected"
    assert resp.json()["rejected_at"] is not None


# --- No API key leak ---


@pytest.mark.asyncio
async def test_no_api_key_in_response(
    client: AsyncClient, user_token: str, approved_security_review_id: str
):
    resp = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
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
    client: AsyncClient, user_token: str, approved_security_review_id: str, monkeypatch
):
    class BadProvider:
        async def generate_development_plan(self, system_prompt: str, user_prompt: str) -> str:
            raise RuntimeError("LLM is down")

    from app.development import router as dev_router_module
    monkeypatch.setattr(dev_router_module, "_get_development_provider", lambda: BadProvider())

    resp = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": "Bad LLM"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "failed"
    assert body["error_message"] is not None


# --- Client cannot set server fields ---


@pytest.mark.asyncio
async def test_client_cannot_set_server_fields(
    client: AsyncClient, user_token: str, approved_security_review_id: str
):
    resp = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={
            "title": "Sneaky",
            "owner_id": "attacker-id",
            "output_json": "{}",
            "readiness_result": "ready",
            "security_gate_result": "pass",
        },
        headers=auth_header(user_token),
    )
    assert resp.status_code == 201
    body = resp.json()
    # Server-computed values should not be overridden
    assert body["readiness_result"] == "conditional_ready"
    assert body["security_gate_result"] == "conditional_pass"


# --- Audit ---


@pytest.mark.asyncio
async def test_audit_log_on_generation(
    client: AsyncClient, user_token: str, project_id: str, approved_security_review_id: str
):
    await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": "Audit Gen"},
        headers=auth_header(user_token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/audit",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    entity_types = [log["entity_type"] for log in resp.json()]
    assert "development_plan" in entity_types


@pytest.mark.asyncio
async def test_audit_log_on_approval(
    client: AsyncClient, user_token: str, project_id: str, approved_security_review_id: str
):
    gen = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": "Audit Approve"},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    await client.post(f"/api/development-plans/{plan_id}/approve", headers=auth_header(user_token))
    resp = await client.get(f"/api/projects/{project_id}/audit", headers=auth_header(user_token))
    actions = [log["action"] for log in resp.json()]
    assert "approved" in actions


@pytest.mark.asyncio
async def test_audit_log_on_rejection(
    client: AsyncClient, user_token: str, project_id: str, approved_security_review_id: str
):
    gen = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": "Audit Reject"},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    await client.post(f"/api/development-plans/{plan_id}/reject", headers=auth_header(user_token))
    resp = await client.get(f"/api/projects/{project_id}/audit", headers=auth_header(user_token))
    actions = [log["action"] for log in resp.json()]
    assert "rejected" in actions


# --- Approval/rejection only from generated ---


@pytest.mark.asyncio
async def test_approve_reject_only_from_generated(
    client: AsyncClient, user_token: str, approved_security_review_id: str
):
    gen = await client.post(
        f"/api/security-reviews/{approved_security_review_id}/development-plans/generate",
        json={"title": "Status Test"},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    await client.post(f"/api/development-plans/{plan_id}/reject", headers=auth_header(user_token))
    # Try to approve rejected plan
    resp = await client.post(f"/api/development-plans/{plan_id}/approve", headers=auth_header(user_token))
    assert resp.status_code == 400
