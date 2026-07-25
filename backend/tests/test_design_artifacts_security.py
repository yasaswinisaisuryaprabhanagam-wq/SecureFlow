"""Security tests for design artifact endpoints — ownership isolation."""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_header, create_user_and_token


@pytest.fixture
async def user_a_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "designa@test.com")


@pytest.fixture
async def user_b_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "designb@test.com")


@pytest.fixture
async def user_a_project_id(client: AsyncClient, user_a_token: str) -> str:
    resp = await client.post(
        "/api/projects",
        json={"name": "User A Design Proj", "description": "A's project"},
        headers=auth_header(user_a_token),
    )
    return resp.json()["id"]


@pytest.fixture
async def user_a_approved_draft_id(
    client: AsyncClient, user_a_token: str, user_a_project_id: str
) -> str:
    gen_resp = await client.post(
        f"/api/projects/{user_a_project_id}/planning-drafts/generate",
        json={"title": "A's Plan", "idea": "Full planning for user A project."},
        headers=auth_header(user_a_token),
    )
    draft_id = gen_resp.json()["id"]
    await client.post(
        f"/api/planning-drafts/{draft_id}/approve",
        headers=auth_header(user_a_token),
    )
    return draft_id


@pytest.fixture
async def user_a_artifact_id(
    client: AsyncClient, user_a_token: str, user_a_approved_draft_id: str
) -> str:
    resp = await client.post(
        f"/api/planning-drafts/{user_a_approved_draft_id}/design-artifacts/generate",
        json={"title": "A's Design"},
        headers=auth_header(user_a_token),
    )
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_user_b_cannot_view_user_a_artifact(
    client: AsyncClient, user_b_token: str, user_a_artifact_id: str
):
    resp = await client.get(
        f"/api/design-artifacts/{user_a_artifact_id}",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_list_user_a_artifacts(
    client: AsyncClient, user_b_token: str, user_a_project_id: str, user_a_artifact_id: str
):
    resp = await client.get(
        f"/api/projects/{user_a_project_id}/design-artifacts",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_approve_user_a_artifact(
    client: AsyncClient, user_b_token: str, user_a_artifact_id: str
):
    resp = await client.post(
        f"/api/design-artifacts/{user_a_artifact_id}/approve",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_reject_user_a_artifact(
    client: AsyncClient, user_b_token: str, user_a_artifact_id: str
):
    resp = await client.post(
        f"/api/design-artifacts/{user_a_artifact_id}/reject",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_generate_from_user_a_draft(
    client: AsyncClient, user_b_token: str, user_a_approved_draft_id: str
):
    resp = await client.post(
        f"/api/planning-drafts/{user_a_approved_draft_id}/design-artifacts/generate",
        json={"title": "B's sneaky design"},
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_no_auth_all_endpoints_return_401(
    client: AsyncClient, user_a_artifact_id: str, user_a_project_id: str, user_a_approved_draft_id: str
):
    endpoints = [
        ("POST", f"/api/planning-drafts/{user_a_approved_draft_id}/design-artifacts/generate"),
        ("GET", f"/api/projects/{user_a_project_id}/design-artifacts"),
        ("GET", f"/api/design-artifacts/{user_a_artifact_id}"),
        ("POST", f"/api/design-artifacts/{user_a_artifact_id}/approve"),
        ("POST", f"/api/design-artifacts/{user_a_artifact_id}/reject"),
    ]
    for method, url in endpoints:
        if method == "GET":
            resp = await client.get(url)
        else:
            resp = await client.post(url, json={"title": "test"})
        assert resp.status_code in (401, 403), f"{method} {url} returned {resp.status_code}"


@pytest.mark.asyncio
async def test_approve_creates_audit_log(
    client: AsyncClient, user_a_token: str, user_a_artifact_id: str, user_a_project_id: str
):
    await client.post(
        f"/api/design-artifacts/{user_a_artifact_id}/approve",
        headers=auth_header(user_a_token),
    )
    resp = await client.get(
        f"/api/projects/{user_a_project_id}/audit",
        headers=auth_header(user_a_token),
    )
    assert resp.status_code == 200
    actions = [log["action"] for log in resp.json()]
    assert "approved" in actions


@pytest.mark.asyncio
async def test_reject_creates_audit_log(
    client: AsyncClient, user_a_token: str, user_a_approved_draft_id: str, user_a_project_id: str
):
    # Generate a new artifact to reject
    gen_resp = await client.post(
        f"/api/planning-drafts/{user_a_approved_draft_id}/design-artifacts/generate",
        json={"title": "Reject Audit Test"},
        headers=auth_header(user_a_token),
    )
    artifact_id = gen_resp.json()["id"]
    await client.post(
        f"/api/design-artifacts/{artifact_id}/reject",
        headers=auth_header(user_a_token),
    )
    resp = await client.get(
        f"/api/projects/{user_a_project_id}/audit",
        headers=auth_header(user_a_token),
    )
    assert resp.status_code == 200
    actions = [log["action"] for log in resp.json()]
    assert "rejected" in actions


@pytest.mark.asyncio
async def test_generate_creates_audit_log(
    client: AsyncClient, user_a_token: str, user_a_approved_draft_id: str, user_a_project_id: str
):
    await client.post(
        f"/api/planning-drafts/{user_a_approved_draft_id}/design-artifacts/generate",
        json={"title": "Audit Gen Test"},
        headers=auth_header(user_a_token),
    )
    resp = await client.get(
        f"/api/projects/{user_a_project_id}/audit",
        headers=auth_header(user_a_token),
    )
    assert resp.status_code == 200
    entity_types = [log["entity_type"] for log in resp.json()]
    assert "design_artifact" in entity_types
