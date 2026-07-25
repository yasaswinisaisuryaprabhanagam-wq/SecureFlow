"""API integration tests for Deployment Readiness."""

import hashlib
import json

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
async def user_token(client: AsyncClient) -> str:
    return await create_user_and_token(client, "depready@test.com")


async def _create_full_chain(client: AsyncClient, token: str, diff: str = SIMPLE_DIFF) -> dict:
    """Create a full artifact chain up to approved security test plan. Returns IDs."""
    headers = auth_header(token)

    # Create project
    resp = await client.post("/api/projects", json={"name": "DepReady Project", "description": "Test"}, headers=headers)
    project_id = resp.json()["id"]

    # Create & approve planning draft
    resp = await client.post(f"/api/projects/{project_id}/planning-drafts/generate", json={"title": "Plan", "idea": "Feature idea for deployment readiness"}, headers=headers)
    planning_id = resp.json()["id"]
    await client.post(f"/api/planning-drafts/{planning_id}/approve", headers=headers)

    # Create & approve design artifact
    resp = await client.post(f"/api/planning-drafts/{planning_id}/design-artifacts/generate", json={"title": "Design"}, headers=headers)
    design_id = resp.json()["id"]
    await client.post(f"/api/design-artifacts/{design_id}/approve", headers=headers)

    # Create & approve security review
    resp = await client.post(f"/api/design-artifacts/{design_id}/security-reviews/generate", json={"title": "SecReview"}, headers=headers)
    security_review_id = resp.json()["id"]
    await client.post(f"/api/security-reviews/{security_review_id}/approve", headers=headers)

    # Create & approve development plan
    resp = await client.post(f"/api/security-reviews/{security_review_id}/development-plans/generate", json={"title": "DevPlan"}, headers=headers)
    dev_plan_id = resp.json()["id"]
    await client.post(f"/api/development-plans/{dev_plan_id}/approve", headers=headers)

    # Create & approve code review
    resp = await client.post(f"/api/development-plans/{dev_plan_id}/code-reviews/generate", json={"title": "CR", "diff_text": diff}, headers=headers)
    code_review_id = resp.json()["id"]
    await client.post(f"/api/code-reviews/{code_review_id}/approve", headers=headers)

    # Create & approve test plan
    resp = await client.post(f"/api/code-reviews/{code_review_id}/test-plans/generate", json={"title": "TP", "diff_text": diff}, headers=headers)
    test_plan_id = resp.json()["id"]
    await client.post(f"/api/test-plans/{test_plan_id}/approve", headers=headers)

    # Create & approve security test plan
    resp = await client.post(f"/api/test-plans/{test_plan_id}/security-test-plans/generate", json={"title": "STP", "diff_text": diff}, headers=headers)
    stp_id = resp.json()["id"]
    await client.post(f"/api/security-test-plans/{stp_id}/approve", headers=headers)

    return {
        "project_id": project_id,
        "planning_id": planning_id,
        "design_id": design_id,
        "security_review_id": security_review_id,
        "dev_plan_id": dev_plan_id,
        "code_review_id": code_review_id,
        "test_plan_id": test_plan_id,
        "stp_id": stp_id,
    }


@pytest.mark.asyncio
async def test_generate_deployment_readiness(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    resp = await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "Deploy Ready", "target_environment": "staging", "release_notes": "v1.0", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "generated"
    assert data["readiness_result"] == "ready_for_release_preparation"
    assert data["deployment_gate_result"] == "ready"
    assert data["code_review_gate_result"] == "pass"
    assert data["security_test_plan_gate_result"] == "ready"
    assert data["diff_hash"] == hashlib.sha256(SIMPLE_DIFF.encode()).hexdigest()
    assert data["output"] is not None
    assert data["deployment_focus"] is not None
    assert data["target_environment"] == "staging"


@pytest.mark.asyncio
async def test_generate_from_unapproved_security_test_plan(client: AsyncClient, user_token: str):
    """Security test plan must be approved."""
    headers = auth_header(user_token)

    # Create full chain but don't approve STP
    resp = await client.post("/api/projects", json={"name": "P", "description": "T"}, headers=headers)
    project_id = resp.json()["id"]

    resp = await client.post(f"/api/projects/{project_id}/planning-drafts/generate", json={"title": "Plan", "idea": "Test idea for deployment readiness"}, headers=headers)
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
    # DO NOT approve

    resp = await client.post(
        f"/api/security-test-plans/{stp_id}/deployment-readiness/generate",
        json={"title": "DR", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    assert resp.status_code == 400
    assert "approved" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_generate_diff_hash_mismatch(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    different_diff = """\
diff --git a/file.py b/file.py
--- a/file.py
+++ b/file.py
@@ -1,3 +1,4 @@
 line1
+different line
 line2
"""
    resp = await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "Mismatch", "diff_text": different_diff},
        headers=headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "failed"
    assert data["readiness_result"] == "blocked"


@pytest.mark.asyncio
async def test_generate_empty_title_rejected(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    resp = await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_generate_empty_diff_rejected(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    resp = await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "Test", "diff_text": ""},
        headers=headers,
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_generate_nonexistent_security_test_plan(client: AsyncClient, user_token: str):
    headers = auth_header(user_token)

    resp = await client.post(
        "/api/security-test-plans/nonexistent-id/deployment-readiness/generate",
        json={"title": "Test", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_list_deployment_readiness(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    # Generate an artifact
    await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "List Test", "target_environment": "staging", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )

    resp = await client.get(f"/api/projects/{chain['project_id']}/deployment-readiness", headers=headers)
    assert resp.status_code == 200
    artifacts = resp.json()
    assert len(artifacts) >= 1
    assert artifacts[0]["title"] == "List Test"


@pytest.mark.asyncio
async def test_get_deployment_readiness_detail(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    gen_resp = await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "Detail Test", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    artifact_id = gen_resp.json()["id"]

    resp = await client.get(f"/api/deployment-readiness/{artifact_id}", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == artifact_id
    assert resp.json()["output"] is not None


@pytest.mark.asyncio
async def test_approve_generated_artifact(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    gen_resp = await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "Approvable", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    artifact_id = gen_resp.json()["id"]
    assert gen_resp.json()["deployment_gate_result"] == "ready"

    resp = await client.post(f"/api/deployment-readiness/{artifact_id}/approve", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"
    assert resp.json()["approved_at"] is not None


@pytest.mark.asyncio
async def test_approve_already_approved_fails(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    gen_resp = await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "Double Approve", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    artifact_id = gen_resp.json()["id"]
    await client.post(f"/api/deployment-readiness/{artifact_id}/approve", headers=headers)

    resp = await client.post(f"/api/deployment-readiness/{artifact_id}/approve", headers=headers)
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_reject_generated_artifact(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    gen_resp = await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "Rejectable", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    artifact_id = gen_resp.json()["id"]

    resp = await client.post(f"/api/deployment-readiness/{artifact_id}/reject", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "rejected"
    assert resp.json()["rejected_at"] is not None


@pytest.mark.asyncio
async def test_reject_already_approved_fails(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    gen_resp = await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "Rej After Approve", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    artifact_id = gen_resp.json()["id"]
    await client.post(f"/api/deployment-readiness/{artifact_id}/approve", headers=headers)

    resp = await client.post(f"/api/deployment-readiness/{artifact_id}/reject", headers=headers)
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_generate_without_auth(client: AsyncClient):
    resp = await client.post(
        "/api/security-test-plans/fake-id/deployment-readiness/generate",
        json={"title": "No Auth", "diff_text": SIMPLE_DIFF},
    )
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_list_without_auth(client: AsyncClient):
    resp = await client.get("/api/projects/fake-id/deployment-readiness")
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_get_without_auth(client: AsyncClient):
    resp = await client.get("/api/deployment-readiness/fake-id")
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_generate_creates_audit_log(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "Audit Test", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )

    resp = await client.get(f"/api/projects/{chain['project_id']}/audit", headers=headers)
    assert resp.status_code == 200
    logs = resp.json()
    dr_logs = [l for l in logs if l["entity_type"] == "deployment_readiness"]
    assert len(dr_logs) >= 1


@pytest.mark.asyncio
async def test_approve_creates_audit_log(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    gen_resp = await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "Audit Approve", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    artifact_id = gen_resp.json()["id"]
    await client.post(f"/api/deployment-readiness/{artifact_id}/approve", headers=headers)

    resp = await client.get(f"/api/projects/{chain['project_id']}/audit", headers=headers)
    logs = resp.json()
    approved_logs = [l for l in logs if l["entity_type"] == "deployment_readiness" and l["action"] == "approved"]
    assert len(approved_logs) >= 1


@pytest.mark.asyncio
async def test_generate_with_release_notes(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    resp = await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "With Notes", "target_environment": "production", "release_notes": "Release v1.0.0 notes", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["target_environment"] == "production"


@pytest.mark.asyncio
async def test_generate_default_target_environment(client: AsyncClient, user_token: str):
    chain = await _create_full_chain(client, user_token)
    headers = auth_header(user_token)

    resp = await client.post(
        f"/api/security-test-plans/{chain['stp_id']}/deployment-readiness/generate",
        json={"title": "Default Env", "diff_text": SIMPLE_DIFF},
        headers=headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["target_environment"] == "unknown"
