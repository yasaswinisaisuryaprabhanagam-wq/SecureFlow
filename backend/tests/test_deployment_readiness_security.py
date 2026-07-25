"""Security/authorization tests for Deployment Readiness — cross-user isolation."""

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
    """Create a full artifact chain for a user including approved security test plan. Returns IDs."""
    headers = auth_header(token)

    resp = await client.post("/api/projects", json={"name": "DR Sec Project", "description": "Test"}, headers=headers)
    project_id = resp.json()["id"]

    resp = await client.post(f"/api/projects/{project_id}/planning-drafts/generate", json={"title": "Plan", "idea": "Feature for deployment readiness security testing"}, headers=headers)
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

    resp = await client.post(f"/api/test-plans/{tp_id}/security-test-plans/generate", json={"title": "STP", "diff_text": SIMPLE_DIFF}, headers=headers)
    stp_id = resp.json()["id"]
    await client.post(f"/api/security-test-plans/{stp_id}/approve", headers=headers)

    # Generate deployment readiness artifact
    resp = await client.post(
        f"/api/security-test-plans/{stp_id}/deployment-readiness/generate",
        json={"title": "DR Artifact", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    artifact_id = resp.json()["id"]

    return {
        "project_id": project_id,
        "stp_id": stp_id,
        "artifact_id": artifact_id,
    }


@pytest.mark.asyncio
async def test_user_b_cannot_view_user_a_artifact(client: AsyncClient):
    token_a = await create_user_and_token(client, "usera_dr@test.com")
    token_b = await create_user_and_token(client, "userb_dr@test.com")

    chain = await _create_full_chain_for_user(client, token_a)

    resp = await client.get(
        f"/api/deployment-readiness/{chain['artifact_id']}",
        headers=auth_header(token_b),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_list_user_a_artifacts(client: AsyncClient):
    token_a = await create_user_and_token(client, "usera_drl@test.com")
    token_b = await create_user_and_token(client, "userb_drl@test.com")

    chain = await _create_full_chain_for_user(client, token_a)

    resp = await client.get(
        f"/api/projects/{chain['project_id']}/deployment-readiness",
        headers=auth_header(token_b),
    )
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_user_b_cannot_approve_user_a_artifact(client: AsyncClient):
    token_a = await create_user_and_token(client, "usera_dra@test.com")
    token_b = await create_user_and_token(client, "userb_dra@test.com")

    chain = await _create_full_chain_for_user(client, token_a)

    resp = await client.post(
        f"/api/deployment-readiness/{chain['artifact_id']}/approve",
        headers=auth_header(token_b),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_reject_user_a_artifact(client: AsyncClient):
    token_a = await create_user_and_token(client, "usera_drr@test.com")
    token_b = await create_user_and_token(client, "userb_drr@test.com")

    chain = await _create_full_chain_for_user(client, token_a)

    resp = await client.post(
        f"/api/deployment-readiness/{chain['artifact_id']}/reject",
        headers=auth_header(token_b),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_user_b_cannot_generate_from_user_a_stp(client: AsyncClient):
    token_a = await create_user_and_token(client, "usera_drg@test.com")
    token_b = await create_user_and_token(client, "userb_drg@test.com")

    chain = await _create_full_chain_for_user(client, token_a)

    resp = await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "Stolen DR", "diff_text": SIMPLE_DIFF},
        headers=auth_header(token_b),
    )
    assert resp.status_code == 404
