"""Tests for planning drafts API endpoints."""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_header, create_user_and_token


@pytest.fixture
async def user_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "plan@test.com")


@pytest.fixture
async def project_id(client: AsyncClient, user_token: str) -> str:
    resp = await client.post(
        "/api/projects",
        json={"name": "Planning Test Project", "description": "For testing planning"},
        headers=auth_header(user_token),
    )
    return resp.json()["id"]


@pytest.fixture
async def generate_data() -> dict:
    return {
        "title": "MVP Plan",
        "idea": "Build a secure project workspace where users can create projects, manage work items, and get AI-assisted planning.",
    }


@pytest.mark.asyncio
async def test_generate_planning_draft(client: AsyncClient, user_token: str, project_id: str, generate_data: dict):
    resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json=generate_data,
        headers=auth_header(user_token),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "generated"
    assert body["title"] == "MVP Plan"
    assert body["project_id"] == project_id
    assert body["output"] is not None
    assert "summary" in body["output"]
    assert "epics" in body["output"]
    assert "security_considerations" in body["output"]


@pytest.mark.asyncio
async def test_generated_draft_has_no_api_key(client: AsyncClient, user_token: str, project_id: str, generate_data: dict):
    resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json=generate_data,
        headers=auth_header(user_token),
    )
    body = resp.json()
    body_text = str(body)
    assert "change-me" not in body_text
    assert "LLM_API_KEY" not in body_text


@pytest.mark.asyncio
async def test_list_planning_drafts(client: AsyncClient, user_token: str, project_id: str, generate_data: dict):
    # Generate a draft first
    await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json=generate_data,
        headers=auth_header(user_token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/planning-drafts",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    drafts = resp.json()
    assert len(drafts) == 1
    assert drafts[0]["title"] == "MVP Plan"
    assert drafts[0]["status"] == "generated"


@pytest.mark.asyncio
async def test_get_planning_draft(client: AsyncClient, user_token: str, project_id: str, generate_data: dict):
    gen_resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json=generate_data,
        headers=auth_header(user_token),
    )
    draft_id = gen_resp.json()["id"]
    resp = await client.get(
        f"/api/planning-drafts/{draft_id}",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    assert resp.json()["id"] == draft_id
    assert resp.json()["output"] is not None


@pytest.mark.asyncio
async def test_approve_generated_draft(client: AsyncClient, user_token: str, project_id: str, generate_data: dict):
    gen_resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json=generate_data,
        headers=auth_header(user_token),
    )
    draft_id = gen_resp.json()["id"]
    resp = await client.post(
        f"/api/planning-drafts/{draft_id}/approve",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"
    assert resp.json()["approved_at"] is not None


@pytest.mark.asyncio
async def test_reject_generated_draft(client: AsyncClient, user_token: str, project_id: str, generate_data: dict):
    gen_resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json=generate_data,
        headers=auth_header(user_token),
    )
    draft_id = gen_resp.json()["id"]
    resp = await client.post(
        f"/api/planning-drafts/{draft_id}/reject",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "rejected"
    assert resp.json()["rejected_at"] is not None


@pytest.mark.asyncio
async def test_cannot_approve_already_approved(client: AsyncClient, user_token: str, project_id: str, generate_data: dict):
    gen_resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json=generate_data,
        headers=auth_header(user_token),
    )
    draft_id = gen_resp.json()["id"]
    await client.post(f"/api/planning-drafts/{draft_id}/approve", headers=auth_header(user_token))
    resp = await client.post(f"/api/planning-drafts/{draft_id}/approve", headers=auth_header(user_token))
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_cannot_reject_already_rejected(client: AsyncClient, user_token: str, project_id: str, generate_data: dict):
    gen_resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json=generate_data,
        headers=auth_header(user_token),
    )
    draft_id = gen_resp.json()["id"]
    await client.post(f"/api/planning-drafts/{draft_id}/reject", headers=auth_header(user_token))
    resp = await client.post(f"/api/planning-drafts/{draft_id}/reject", headers=auth_header(user_token))
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_invalid_idea_too_short(client: AsyncClient, user_token: str, project_id: str):
    resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json={"title": "Plan", "idea": "short"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_empty_title_rejected(client: AsyncClient, user_token: str, project_id: str):
    resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json={"title": "", "idea": "A valid idea that is long enough to pass validation checks"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_invalid_llm_output_creates_failed_draft(client: AsyncClient, user_token: str, project_id: str, monkeypatch):
    """When the LLM returns invalid output, the draft is saved with status 'failed'."""

    class BadProvider:
        async def generate_plan(self, system_prompt: str, user_prompt: str) -> str:
            return "This is not valid JSON at all"

    from app.planning import router as planning_router_module
    monkeypatch.setattr(planning_router_module, "_get_llm_provider", lambda: BadProvider())

    resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json={"title": "Bad Plan", "idea": "Some valid idea text that is long enough to pass input validation"},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "failed"
    assert body["output"] is None
    assert body["error_message"] is not None
    assert "parsing failed" in body["error_message"].lower() or "json" in body["error_message"].lower()


@pytest.mark.asyncio
async def test_audit_log_created_on_generation(client: AsyncClient, user_token: str, project_id: str, generate_data: dict):
    await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json=generate_data,
        headers=auth_header(user_token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/audit",
        headers=auth_header(user_token),
    )
    logs = resp.json()
    planning_logs = [l for l in logs if l["entity_type"] == "planning_draft"]
    assert len(planning_logs) >= 1
    assert planning_logs[0]["action"] == "created"


@pytest.mark.asyncio
async def test_audit_log_created_on_approval(client: AsyncClient, user_token: str, project_id: str, generate_data: dict):
    gen_resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json=generate_data,
        headers=auth_header(user_token),
    )
    draft_id = gen_resp.json()["id"]
    await client.post(f"/api/planning-drafts/{draft_id}/approve", headers=auth_header(user_token))
    resp = await client.get(f"/api/projects/{project_id}/audit", headers=auth_header(user_token))
    logs = resp.json()
    approve_logs = [l for l in logs if l["entity_type"] == "planning_draft" and l["action"] == "approved"]
    assert len(approve_logs) == 1


@pytest.mark.asyncio
async def test_audit_log_created_on_rejection(client: AsyncClient, user_token: str, project_id: str, generate_data: dict):
    gen_resp = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json=generate_data,
        headers=auth_header(user_token),
    )
    draft_id = gen_resp.json()["id"]
    await client.post(f"/api/planning-drafts/{draft_id}/reject", headers=auth_header(user_token))
    resp = await client.get(f"/api/projects/{project_id}/audit", headers=auth_header(user_token))
    logs = resp.json()
    reject_logs = [l for l in logs if l["entity_type"] == "planning_draft" and l["action"] == "rejected"]
    assert len(reject_logs) == 1
