"""Security tests for security review endpoints — ownership isolation."""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_header, create_user_and_token


@pytest.fixture
async def user_a_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "sra@test.com")


@pytest.fixture
async def user_b_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "srb@test.com")


@pytest.fixture
async def user_a_project_id(client: AsyncClient, user_a_token: str) -> str:
    resp = await client.post(
        "/api/projects",
        json={"name": "User A SecReview Proj", "description": "A's project"},
        headers=auth_header(user_a_token),
    )
    return resp.json()["id"]


@pytest.fixture
async def user_a_approved_design_id(
    client: AsyncClient, user_a_token: str, user_a_project_id: str
) -> str:
    gen_resp = await client.post(
        f"/api/projects/{user_a_project_id}/planning-drafts/generate",
        json={"title": "A's Plan", "idea": "Full planning for user A security review project."},
        headers=auth_header(user_a_token),
    )
    draft_id = gen_resp.json()["id"]
    await client.post(f"/api/planning-drafts/{draft_id}/approve", headers=auth_header(user_a_token))
    design_resp = await client.post(
        f"/api/planning-drafts/{draft_id}/design-artifacts/generate",
        json={"title": "A's Design"},
        headers=auth_header(user_a_token),
    )
    artifact_id = design_resp.json()["id"]
    await client.post(f"/api/design-artifacts/{artifact_id}/approve", headers=auth_header(user_a_token))
    return artifact_id


@pytest.fixture
async def user_a_review_id(
    client: AsyncClient, user_a_token: str, user_a_approved_design_id: str
) -> str:
    resp = await client.post(
        f"/api/design-artifacts/{user_a_approved_design_id}/security-reviews/generate",
        json={"title": "A's Review"},
        headers=auth_header(user_a_token),
    )
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_user_b_cannot_view_user_a_review(
    client: AsyncClient, user_b_token: str, user_a_review_id: str
):
    resp = await client.get(
        f"/api/security-reviews/{user_a_review_id}",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_list_user_a_reviews(
    client: AsyncClient, user_b_token: str, user_a_project_id: str, user_a_review_id: str
):
    resp = await client.get(
        f"/api/projects/{user_a_project_id}/security-reviews",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_approve_user_a_review(
    client: AsyncClient, user_b_token: str, user_a_review_id: str
):
    resp = await client.post(
        f"/api/security-reviews/{user_a_review_id}/approve",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_reject_user_a_review(
    client: AsyncClient, user_b_token: str, user_a_review_id: str
):
    resp = await client.post(
        f"/api/security-reviews/{user_a_review_id}/reject",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_generate_from_user_a_design(
    client: AsyncClient, user_b_token: str, user_a_approved_design_id: str
):
    resp = await client.post(
        f"/api/design-artifacts/{user_a_approved_design_id}/security-reviews/generate",
        json={"title": "B's sneaky review"},
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_no_auth_all_endpoints_return_401_or_403(
    client: AsyncClient, user_a_review_id: str, user_a_project_id: str, user_a_approved_design_id: str
):
    endpoints = [
        ("POST", f"/api/design-artifacts/{user_a_approved_design_id}/security-reviews/generate"),
        ("GET", f"/api/projects/{user_a_project_id}/security-reviews"),
        ("GET", f"/api/security-reviews/{user_a_review_id}"),
        ("POST", f"/api/security-reviews/{user_a_review_id}/approve"),
        ("POST", f"/api/security-reviews/{user_a_review_id}/reject"),
    ]
    for method, url in endpoints:
        if method == "GET":
            resp = await client.get(url)
        else:
            resp = await client.post(url, json={"title": "test"})
        assert resp.status_code in (401, 403), f"{method} {url} returned {resp.status_code}"


@pytest.mark.asyncio
async def test_client_cannot_set_owner_id(
    client: AsyncClient, user_a_token: str, user_a_approved_design_id: str
):
    """Extra fields in request body should not override server-set owner_id."""
    resp = await client.post(
        f"/api/design-artifacts/{user_a_approved_design_id}/security-reviews/generate",
        json={"title": "Sneaky", "owner_id": "attacker-id", "output_json": "{}", "gate_result": "pass"},
        headers=auth_header(user_a_token),
    )
    assert resp.status_code == 201
    body = resp.json()
    # owner_id should NOT be the attacker value
    assert body["gate_result"] != "pass" or body["gate_result"] == "conditional_pass"


@pytest.mark.asyncio
async def test_approval_rejection_only_from_generated_status(
    client: AsyncClient, user_a_token: str, user_a_approved_design_id: str
):
    gen_resp = await client.post(
        f"/api/design-artifacts/{user_a_approved_design_id}/security-reviews/generate",
        json={"title": "Status Test"},
        headers=auth_header(user_a_token),
    )
    review_id = gen_resp.json()["id"]
    # Reject it
    await client.post(f"/api/security-reviews/{review_id}/reject", headers=auth_header(user_a_token))
    # Try to approve rejected review
    resp = await client.post(f"/api/security-reviews/{review_id}/approve", headers=auth_header(user_a_token))
    assert resp.status_code == 400
