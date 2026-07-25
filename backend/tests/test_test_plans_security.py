"""Security tests for Test Plan API — cross-user isolation."""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_header, create_user_and_token


SIMPLE_DIFF = """\
diff --git a/backend/app/auth/router.py b/backend/app/auth/router.py
--- a/backend/app/auth/router.py
+++ b/backend/app/auth/router.py
@@ -10,3 +10,5 @@ def login():
     pass
+def new_function():
+    return True
"""


@pytest.fixture
async def user_a_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "tp_usera@test.com")


@pytest.fixture
async def user_b_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "tp_userb@test.com")


@pytest.fixture
async def user_a_plan(client: AsyncClient, user_a_token: str) -> dict:
    """Create a full chain + test plan for user A."""
    # Project
    proj = await client.post(
        "/api/projects",
        json={"name": "A Project", "description": "User A"},
        headers=auth_header(user_a_token),
    )
    project_id = proj.json()["id"]

    # Planning
    gen = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json={"title": "Plan A", "idea": "Feature A."},
        headers=auth_header(user_a_token),
    )
    draft_id = gen.json()["id"]
    await client.post(f"/api/planning-drafts/{draft_id}/approve", headers=auth_header(user_a_token))

    # Design
    design = await client.post(
        f"/api/planning-drafts/{draft_id}/design-artifacts/generate",
        json={"title": "Design A"},
        headers=auth_header(user_a_token),
    )
    artifact_id = design.json()["id"]
    await client.post(f"/api/design-artifacts/{artifact_id}/approve", headers=auth_header(user_a_token))

    # Security Review
    review = await client.post(
        f"/api/design-artifacts/{artifact_id}/security-reviews/generate",
        json={"title": "SR A"},
        headers=auth_header(user_a_token),
    )
    review_id = review.json()["id"]
    await client.post(f"/api/security-reviews/{review_id}/approve", headers=auth_header(user_a_token))

    # Development Plan
    dp = await client.post(
        f"/api/security-reviews/{review_id}/development-plans/generate",
        json={"title": "DP A"},
        headers=auth_header(user_a_token),
    )
    dp_id = dp.json()["id"]
    await client.post(f"/api/development-plans/{dp_id}/approve", headers=auth_header(user_a_token))

    # Code Review
    cr = await client.post(
        f"/api/development-plans/{dp_id}/code-reviews/generate",
        json={"title": "CR A", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_a_token),
    )
    cr_id = cr.json()["id"]
    await client.post(f"/api/code-reviews/{cr_id}/approve", headers=auth_header(user_a_token))

    # Test Plan
    tp = await client.post(
        f"/api/code-reviews/{cr_id}/test-plans/generate",
        json={"title": "TP A", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_a_token),
    )
    return {"plan_id": tp.json()["id"], "project_id": project_id, "cr_id": cr_id}


@pytest.mark.asyncio
async def test_user_b_cannot_view_user_a_plan(
    client: AsyncClient, user_b_token: str, user_a_plan: dict
):
    resp = await client.get(
        f"/api/test-plans/{user_a_plan['plan_id']}",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_list_user_a_plans(
    client: AsyncClient, user_b_token: str, user_a_plan: dict
):
    resp = await client.get(
        f"/api/projects/{user_a_plan['project_id']}/test-plans",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_approve_user_a_plan(
    client: AsyncClient, user_b_token: str, user_a_plan: dict
):
    resp = await client.post(
        f"/api/test-plans/{user_a_plan['plan_id']}/approve",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_reject_user_a_plan(
    client: AsyncClient, user_b_token: str, user_a_plan: dict
):
    resp = await client.post(
        f"/api/test-plans/{user_a_plan['plan_id']}/reject",
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_generate_on_user_a_review(
    client: AsyncClient, user_b_token: str, user_a_plan: dict
):
    resp = await client.post(
        f"/api/code-reviews/{user_a_plan['cr_id']}/test-plans/generate",
        json={"title": "Hijack", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_b_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_invalid_token_rejected(client: AsyncClient, user_a_plan: dict):
    resp = await client.get(
        f"/api/test-plans/{user_a_plan['plan_id']}",
        headers=auth_header("invalid-token-xyz"),
    )
    assert resp.status_code == 401
