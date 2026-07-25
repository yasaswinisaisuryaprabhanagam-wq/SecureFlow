"""Security tests for development plan endpoints — ownership isolation."""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_header, create_user_and_token


@pytest.fixture
async def user_a_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "dpa@test.com")


@pytest.fixture
async def user_b_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "dpb@test.com")


@pytest.fixture
async def user_a_project_id(client: AsyncClient, user_a_token: str) -> str:
    resp = await client.post(
        "/api/projects",
        json={"name": "User A DevPlan Proj", "description": "A's project"},
        headers=auth_header(user_a_token),
    )
    return resp.json()["id"]


@pytest.fixture
async def user_a_approved_review_id(
    client: AsyncClient, user_a_token: str, user_a_project_id: str
) -> str:
    """Full chain: planning → design → security review, all approved."""
    gen = await client.post(
        f"/api/projects/{user_a_project_id}/planning-drafts/generate",
        json={"title": "A's Plan", "idea": "Full chain for dev plan security testing."},
        headers=auth_header(user_a_token),
    )
    draft_id = gen.json()["id"]
    await client.post(f"/api/planning-drafts/{draft_id}/approve", headers=auth_header(user_a_token))

    design = await client.post(
        f"/api/planning-drafts/{draft_id}/design-artifacts/generate",
        json={"title": "A's Design"},
        headers=auth_header(user_a_token),
    )
    artifact_id = design.json()["id"]
    await client.post(f"/api/design-artifacts/{artifact_id}/approve", headers=auth_header(user_a_token))

    review = await client.post(
        f"/api/design-artifacts/{artifact_id}/security-reviews/generate",
        json={"title": "A's Review"},
        headers=auth_header(user_a_token),
    )
    review_id = review.json()["id"]
    await client.post(f"/api/security-reviews/{review_id}/approve", headers=auth_header(user_a_token))
    return review_id


@pytest.fixture
async def user_a_plan_id(
    client: AsyncClient, user_a_token: str, user_a_approved_review_id: str
) -> str:
    resp = await client.post(
        f"/api/security-reviews/{user_a_approved_review_id}/development-plans/generate",
        json={"title": "A's Dev Plan"},
        headers=auth_header(user_a_token),
    )
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_user_b_cannot_generate_from_user_a_review(
    client: AsyncClient, user_b_token: str, user_a_approved_review_id: str
):
    resp = await client.post(
        f"/api/security-reviews/{user_a_approved_review_id}/development-plans/generate",
        json={"title": "B's sneaky plan"},
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_view_user_a_plan(
    client: AsyncClient, user_b_token: str, user_a_plan_id: str
):
    resp = await client.get(
        f"/api/development-plans/{user_a_plan_id}",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_list_user_a_plans(
    client: AsyncClient, user_b_token: str, user_a_project_id: str, user_a_plan_id: str
):
    resp = await client.get(
        f"/api/projects/{user_a_project_id}/development-plans",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_approve_user_a_plan(
    client: AsyncClient, user_b_token: str, user_a_plan_id: str
):
    resp = await client.post(
        f"/api/development-plans/{user_a_plan_id}/approve",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_reject_user_a_plan(
    client: AsyncClient, user_b_token: str, user_a_plan_id: str
):
    resp = await client.post(
        f"/api/development-plans/{user_a_plan_id}/reject",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_no_auth_all_endpoints_return_401_or_403(
    client: AsyncClient, user_a_plan_id: str, user_a_project_id: str, user_a_approved_review_id: str
):
    endpoints = [
        ("POST", f"/api/security-reviews/{user_a_approved_review_id}/development-plans/generate"),
        ("GET", f"/api/projects/{user_a_project_id}/development-plans"),
        ("GET", f"/api/development-plans/{user_a_plan_id}"),
        ("POST", f"/api/development-plans/{user_a_plan_id}/approve"),
        ("POST", f"/api/development-plans/{user_a_plan_id}/reject"),
    ]
    for method, url in endpoints:
        if method == "GET":
            resp = await client.get(url)
        else:
            resp = await client.post(url, json={"title": "test"})
        assert resp.status_code in (401, 403), f"{method} {url} returned {resp.status_code}"
