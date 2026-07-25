"""Tests for design artifact API endpoints."""

import json

import pytest
from httpx import AsyncClient

from tests.conftest import auth_header, create_user_and_token


@pytest.fixture
async def user_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "design@test.com")


@pytest.fixture
async def project_id(client: AsyncClient, user_token: str) -> str:
    resp = await client.post(
        "/api/projects",
        json={"name": "Design Test Project", "description": "For testing design"},
        headers=auth_header(user_token),
    )
    return resp.json()["id"]


@pytest.fixture
async def approved_draft_id(client: AsyncClient, user_token: str, project_id: str) -> str:
    """Generate and approve a planning draft."""
    gen_resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json={"title": "Plan", "idea": "Build a feature with full planning and design."},
        headers=auth_header(user_token),
    )
    draft_id = gen_resp.json()["id"]
    await client.post(
        f"/api/planning-drafts/{draft_id}/approve",
        headers=auth_header(user_token),
    )
    return draft_id


@pytest.fixture
async def unapproved_draft_id(client: AsyncClient, user_token: str, project_id: str) -> str:
    """Generate a planning draft but do NOT approve it."""
    gen_resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json={"title": "Unapproved Plan", "idea": "Plan that stays in generated status for testing."},
        headers=auth_header(user_token),
    )
    return gen_resp.json()["id"]


# --- Generate ---


@pytest.mark.asyncio
async def test_generate_design_artifact(
    client: AsyncClient, user_token: str, approved_draft_id: str
):
    resp = await client.post(
        f"/api/planning-drafts/{approved_draft_id}/design-artifacts/generate",
        json={"title": "MVP Design"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "generated"
    assert body["title"] == "MVP Design"
    assert body["planning_draft_id"] == approved_draft_id
    assert body["output"] is not None
    assert "summary" in body["output"]
    assert "architecture_overview" in body["output"]
    assert "components" in body["output"]
    assert "security_design" in body["output"]
    assert "threat_model" in body["output"]


@pytest.mark.asyncio
async def test_generate_from_unapproved_draft_fails(
    client: AsyncClient, user_token: str, unapproved_draft_id: str
):
    resp = await client.post(
        f"/api/planning-drafts/{unapproved_draft_id}/design-artifacts/generate",
        json={"title": "Should Fail"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 400
    assert "approved" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_generate_from_nonexistent_draft(client: AsyncClient, user_token: str):
    resp = await client.post(
        "/api/planning-drafts/nonexistent-id/design-artifacts/generate",
        json={"title": "Bad Draft"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_generate_without_title_fails(
    client: AsyncClient, user_token: str, approved_draft_id: str
):
    resp = await client.post(
        f"/api/planning-drafts/{approved_draft_id}/design-artifacts/generate",
        json={"title": ""},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_generate_without_auth(client: AsyncClient, approved_draft_id: str):
    resp = await client.post(
        f"/api/planning-drafts/{approved_draft_id}/design-artifacts/generate",
        json={"title": "No Auth"},
    )
    assert resp.status_code in (401, 403)


# --- List ---


@pytest.mark.asyncio
async def test_list_design_artifacts(
    client: AsyncClient, user_token: str, project_id: str, approved_draft_id: str
):
    # Generate one artifact
    await client.post(
        f"/api/planning-drafts/{approved_draft_id}/design-artifacts/generate",
        json={"title": "Design A"},
        headers=auth_header(user_token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/design-artifacts",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) >= 1
    assert items[0]["title"] == "Design A"


@pytest.mark.asyncio
async def test_list_artifacts_nonexistent_project(client: AsyncClient, user_token: str):
    resp = await client.get(
        "/api/projects/nonexistent-id/design-artifacts",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 404


# --- Get ---


@pytest.mark.asyncio
async def test_get_design_artifact(
    client: AsyncClient, user_token: str, approved_draft_id: str
):
    gen_resp = await client.post(
        f"/api/planning-drafts/{approved_draft_id}/design-artifacts/generate",
        json={"title": "Get Test"},
        headers=auth_header(user_token),
    )
    artifact_id = gen_resp.json()["id"]
    resp = await client.get(
        f"/api/design-artifacts/{artifact_id}",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    assert resp.json()["id"] == artifact_id
    assert resp.json()["output"] is not None


@pytest.mark.asyncio
async def test_get_nonexistent_artifact(client: AsyncClient, user_token: str):
    resp = await client.get(
        "/api/design-artifacts/nonexistent-id",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 404


# --- Approve ---


@pytest.mark.asyncio
async def test_approve_design_artifact(
    client: AsyncClient, user_token: str, approved_draft_id: str
):
    gen_resp = await client.post(
        f"/api/planning-drafts/{approved_draft_id}/design-artifacts/generate",
        json={"title": "Approve Test"},
        headers=auth_header(user_token),
    )
    artifact_id = gen_resp.json()["id"]
    resp = await client.post(
        f"/api/design-artifacts/{artifact_id}/approve",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "approved"
    assert body["approved_at"] is not None


@pytest.mark.asyncio
async def test_approve_already_approved_fails(
    client: AsyncClient, user_token: str, approved_draft_id: str
):
    gen_resp = await client.post(
        f"/api/planning-drafts/{approved_draft_id}/design-artifacts/generate",
        json={"title": "Double Approve"},
        headers=auth_header(user_token),
    )
    artifact_id = gen_resp.json()["id"]
    await client.post(
        f"/api/design-artifacts/{artifact_id}/approve",
        headers=auth_header(user_token),
    )
    resp = await client.post(
        f"/api/design-artifacts/{artifact_id}/approve",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 400


# --- Reject ---


@pytest.mark.asyncio
async def test_reject_design_artifact(
    client: AsyncClient, user_token: str, approved_draft_id: str
):
    gen_resp = await client.post(
        f"/api/planning-drafts/{approved_draft_id}/design-artifacts/generate",
        json={"title": "Reject Test"},
        headers=auth_header(user_token),
    )
    artifact_id = gen_resp.json()["id"]
    resp = await client.post(
        f"/api/design-artifacts/{artifact_id}/reject",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "rejected"
    assert body["rejected_at"] is not None


# --- No API key leak ---


@pytest.mark.asyncio
async def test_generated_artifact_has_no_api_key(
    client: AsyncClient, user_token: str, approved_draft_id: str
):
    resp = await client.post(
        f"/api/planning-drafts/{approved_draft_id}/design-artifacts/generate",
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
    client: AsyncClient, user_token: str, approved_draft_id: str, monkeypatch
):
    """When the LLM provider raises, the artifact is persisted with status 'failed'."""

    class BadDesignProvider:
        async def generate_design(self, system_prompt: str, user_prompt: str) -> str:
            raise RuntimeError("LLM is down")

    from app.design import router as design_router_module

    monkeypatch.setattr(
        design_router_module, "_get_design_provider", lambda: BadDesignProvider()
    )
    resp = await client.post(
        f"/api/planning-drafts/{approved_draft_id}/design-artifacts/generate",
        json={"title": "Bad LLM"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "failed"
    assert body["error_message"] is not None
    assert "LLM" in body["error_message"] or "error" in body["error_message"].lower()
