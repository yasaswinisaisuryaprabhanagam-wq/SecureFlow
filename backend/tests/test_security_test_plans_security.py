"""Security/authorization tests for Security Test Plans — cross-user isolation."""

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


async def _create_full_chain_for_user(client: AsyncClient, token: str) -> dict:
    """Create a full artifact chain for a user. Returns IDs."""
    headers = auth_header(token)

    resp = await client.post("/api/projects", json={"name": "Sec Project", "description": "Test"}, headers=headers)
    project_id = resp.json()["id"]

    resp = await client.post(f"/api/projects/{project_id}/planning-drafts/generate", json={"title": "Plan", "idea": "Feature idea for security testing"}, headers=headers)
    planning_id = resp.json()["id"]
    await client.post(f"/api/planning-drafts/{planning_id}/approve", headers=headers)

    resp = await client.post(f"/api/planning-drafts/{planning_id}/design-artifacts/generate", json={"title": "D"}, headers=headers)
    design_id = resp.json()["id"]
    await client.post(f"/api/design-artifacts/{design_id}/approve", headers=headers)

    resp = await client.post(f"/api/design-artifacts/{design_id}/security-reviews/generate", json={"title": "SR"}, headers=headers)
    sr_id = resp.json()["id"]
    await client.post(f"/api/security-reviews/{sr_id}/approve", headers=headers)

    resp = await client.post(f"/api/security-reviews/{sr_id}/development-plans/generate", json={"title": "DP"}, headers=headers)
    dp_id = resp.json()["id"]
    await client.post(f"/api/development-plans/{dp_id}/approve", headers=headers)

    resp = await client.post(f"/api/development-plans/{dp_id}/code-reviews/generate", json={"title": "CR", "diff_text": SIMPLE_DIFF}, headers=headers)
    cr_id = resp.json()["id"]
    await client.post(f"/api/code-reviews/{cr_id}/approve", headers=headers)

    resp = await client.post(f"/api/code-reviews/{cr_id}/test-plans/generate", json={"title": "TP", "diff_text": SIMPLE_DIFF}, headers=headers)
    tp_id = resp.json()["id"]
    await client.post(f"/api/test-plans/{tp_id}/approve", headers=headers)

    # Generate security test plan
    resp = await client.post(
        f"/api/test-plans/{tp_id}/security-test-plans/generate",
        json={"title": "STP A", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    stp_id = resp.json()["id"]

    return {
        "project_id": project_id,
        "test_plan_id": tp_id,
        "security_test_plan_id": stp_id,
    }


@pytest.mark.asyncio
async def test_user_b_cannot_view_user_a_plan(client: AsyncClient):
    token_a = await create_user_and_token(client, "usera_stp@test.com")
    token_b = await create_user_and_token(client, "userb_stp@test.com")

    chain = await _create_full_chain_for_user(client, token_a)

    resp = await client.get(
        f"/api/security-test-plans/{chain['security_test_plan_id']}",
        headers=auth_header(token_b),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_list_user_a_plans(client: AsyncClient):
    token_a = await create_user_and_token(client, "usera_stpl@test.com")
    token_b = await create_user_and_token(client, "userb_stpl@test.com")

    chain = await _create_full_chain_for_user(client, token_a)

    resp = await client.get(
        f"/api/projects/{chain['project_id']}/security-test-plans",
        headers=auth_header(token_b),
    )
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_user_b_cannot_approve_user_a_plan(client: AsyncClient):
    token_a = await create_user_and_token(client, "usera_stpa@test.com")
    token_b = await create_user_and_token(client, "userb_stpa@test.com")

    chain = await _create_full_chain_for_user(client, token_a)

    resp = await client.post(
        f"/api/security-test-plans/{chain['security_test_plan_id']}/approve",
        headers=auth_header(token_b),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_reject_user_a_plan(client: AsyncClient):
    token_a = await create_user_and_token(client, "usera_stpr@test.com")
    token_b = await create_user_and_token(client, "userb_stpr@test.com")

    chain = await _create_full_chain_for_user(client, token_a)

    resp = await client.post(
        f"/api/security-test-plans/{chain['security_test_plan_id']}/reject",
        headers=auth_header(token_b),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_generate_on_user_a_test_plan(client: AsyncClient):
    token_a = await create_user_and_token(client, "usera_stpg@test.com")
    token_b = await create_user_and_token(client, "userb_stpg@test.com")

    chain = await _create_full_chain_for_user(client, token_a)

    resp = await client.post(
        f"/api/test-plans/{chain['test_plan_id']}/security-test-plans/generate",
        json={"title": "Steal", "diff_text": SIMPLE_DIFF},
        headers=auth_header(token_b),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_invalid_token_rejected(client: AsyncClient):
    resp = await client.get(
        "/api/security-test-plans/fake-id",
        headers={"Authorization": "Bearer invalid-token"},
    )
    assert resp.status_code == 401
