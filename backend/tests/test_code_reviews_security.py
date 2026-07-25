"""Security / authorization tests for Code Review endpoints."""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_header, create_user_and_token


SIMPLE_DIFF = """\
diff --git a/file.py b/file.py
--- a/file.py
+++ b/file.py
@@ -1,2 +1,3 @@
 line1
+added
"""


@pytest.fixture
async def user_a_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "cr_usera@test.com")


@pytest.fixture
async def user_b_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "cr_userb@test.com")


@pytest.fixture
async def user_a_project_and_plan(
    client: AsyncClient, user_a_token: str
) -> tuple[str, str]:
    """Full chain for user A: project → planning → design → security review → dev plan (approved)."""
    proj = await client.post(
        "/api/projects",
        json={"name": "A CR Proj"},
        headers=auth_header(user_a_token),
    )
    project_id = proj.json()["id"]

    gen = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json={"title": "Plan", "idea": "Feature for code review security testing."},
        headers=auth_header(user_a_token),
    )
    draft_id = gen.json()["id"]
    await client.post(f"/api/planning-drafts/{draft_id}/approve", headers=auth_header(user_a_token))

    design = await client.post(
        f"/api/planning-drafts/{draft_id}/design-artifacts/generate",
        json={"title": "Design"},
        headers=auth_header(user_a_token),
    )
    art_id = design.json()["id"]
    await client.post(f"/api/design-artifacts/{art_id}/approve", headers=auth_header(user_a_token))

    review = await client.post(
        f"/api/design-artifacts/{art_id}/security-reviews/generate",
        json={"title": "SR"},
        headers=auth_header(user_a_token),
    )
    sr_id = review.json()["id"]
    await client.post(f"/api/security-reviews/{sr_id}/approve", headers=auth_header(user_a_token))

    dp = await client.post(
        f"/api/security-reviews/{sr_id}/development-plans/generate",
        json={"title": "DP"},
        headers=auth_header(user_a_token),
    )
    dp_id = dp.json()["id"]
    await client.post(f"/api/development-plans/{dp_id}/approve", headers=auth_header(user_a_token))
    return project_id, dp_id


@pytest.fixture
async def user_a_review_id(
    client: AsyncClient, user_a_token: str, user_a_project_and_plan: tuple[str, str]
) -> str:
    _, dp_id = user_a_project_and_plan
    gen = await client.post(
        f"/api/development-plans/{dp_id}/code-reviews/generate",
        json={"title": "A Review", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_a_token),
    )
    return gen.json()["id"]


# --- Cross-user access ---


@pytest.mark.asyncio
async def test_user_b_cannot_generate_from_user_a_plan(
    client: AsyncClient, user_b_token: str, user_a_project_and_plan: tuple[str, str]
):
    _, dp_id = user_a_project_and_plan
    resp = await client.post(
        f"/api/development-plans/{dp_id}/code-reviews/generate",
        json={"title": "B tries", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_view_user_a_review(
    client: AsyncClient, user_b_token: str, user_a_review_id: str
):
    resp = await client.get(
        f"/api/code-reviews/{user_a_review_id}",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_list_user_a_reviews(
    client: AsyncClient, user_b_token: str, user_a_project_and_plan: tuple[str, str]
):
    project_id, _ = user_a_project_and_plan
    resp = await client.get(
        f"/api/projects/{project_id}/code-reviews",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_approve_user_a_review(
    client: AsyncClient, user_b_token: str, user_a_review_id: str
):
    resp = await client.post(
        f"/api/code-reviews/{user_a_review_id}/approve",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_reject_user_a_review(
    client: AsyncClient, user_b_token: str, user_a_review_id: str
):
    resp = await client.post(
        f"/api/code-reviews/{user_a_review_id}/reject",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_no_auth_all_endpoints_rejected(client: AsyncClient):
    resp = await client.post(
        "/api/development-plans/fake-id/code-reviews/generate",
        json={"title": "Test", "diff_text": SIMPLE_DIFF},
    )
    assert resp.status_code in (401, 403)

    resp = await client.get("/api/projects/fake-id/code-reviews")
    assert resp.status_code in (401, 403)

    resp = await client.get("/api/code-reviews/fake-id")
    assert resp.status_code in (401, 403)

    resp = await client.post("/api/code-reviews/fake-id/approve")
    assert resp.status_code in (401, 403)

    resp = await client.post("/api/code-reviews/fake-id/reject")
    assert resp.status_code in (401, 403)
