"""Tests for Test Plan API endpoints."""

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
    return await create_user_and_token(client, "testplan@test.com")


@pytest.fixture
async def project_id(client: AsyncClient, user_token: str) -> str:
    resp = await client.post(
        "/api/projects",
        json={"name": "TP Project", "description": "For test plan testing"},
        headers=auth_header(user_token),
    )
    return resp.json()["id"]


@pytest.fixture
async def approved_code_review_id(
    client: AsyncClient, user_token: str, project_id: str
) -> str:
    """Full chain: Planning → Design → Security → Dev Plan → Code Review → approved."""
    # Planning
    gen = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json={"title": "Plan", "idea": "Feature for test plan testing."},
        headers=auth_header(user_token),
    )
    draft_id = gen.json()["id"]
    await client.post(f"/api/planning-drafts/{draft_id}/approve", headers=auth_header(user_token))

    # Design
    design = await client.post(
        f"/api/planning-drafts/{draft_id}/design-artifacts/generate",
        json={"title": "Design"},
        headers=auth_header(user_token),
    )
    artifact_id = design.json()["id"]
    await client.post(f"/api/design-artifacts/{artifact_id}/approve", headers=auth_header(user_token))

    # Security Review
    review = await client.post(
        f"/api/design-artifacts/{artifact_id}/security-reviews/generate",
        json={"title": "Security Review"},
        headers=auth_header(user_token),
    )
    review_id = review.json()["id"]
    await client.post(f"/api/security-reviews/{review_id}/approve", headers=auth_header(user_token))

    # Development Plan
    dp = await client.post(
        f"/api/security-reviews/{review_id}/development-plans/generate",
        json={"title": "Dev Plan"},
        headers=auth_header(user_token),
    )
    dp_id = dp.json()["id"]
    await client.post(f"/api/development-plans/{dp_id}/approve", headers=auth_header(user_token))

    # Code Review
    cr = await client.post(
        f"/api/development-plans/{dp_id}/code-reviews/generate",
        json={"title": "CR for TP", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    cr_id = cr.json()["id"]
    # Mock produces gate_result="pass", so we can approve
    await client.post(f"/api/code-reviews/{cr_id}/approve", headers=auth_header(user_token))

    return cr_id


@pytest.fixture
async def unapproved_code_review_id(
    client: AsyncClient, user_token: str, project_id: str
) -> str:
    """Full chain but code review NOT approved."""
    gen = await client.post(
        f"/api/projects/{project_id}/planning-drafts/generate",
        json={"title": "Plan2", "idea": "Another feature."},
        headers=auth_header(user_token),
    )
    draft_id = gen.json()["id"]
    await client.post(f"/api/planning-drafts/{draft_id}/approve", headers=auth_header(user_token))

    design = await client.post(
        f"/api/planning-drafts/{draft_id}/design-artifacts/generate",
        json={"title": "Design2"},
        headers=auth_header(user_token),
    )
    artifact_id = design.json()["id"]
    await client.post(f"/api/design-artifacts/{artifact_id}/approve", headers=auth_header(user_token))

    review = await client.post(
        f"/api/design-artifacts/{artifact_id}/security-reviews/generate",
        json={"title": "SR2"},
        headers=auth_header(user_token),
    )
    review_id = review.json()["id"]
    await client.post(f"/api/security-reviews/{review_id}/approve", headers=auth_header(user_token))

    dp = await client.post(
        f"/api/security-reviews/{review_id}/development-plans/generate",
        json={"title": "DP2"},
        headers=auth_header(user_token),
    )
    dp_id = dp.json()["id"]
    await client.post(f"/api/development-plans/{dp_id}/approve", headers=auth_header(user_token))

    cr = await client.post(
        f"/api/development-plans/{dp_id}/code-reviews/generate",
        json={"title": "Unapproved CR", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    return cr.json()["id"]


# --- Generate ---


@pytest.mark.asyncio
async def test_generate_test_plan(
    client: AsyncClient, user_token: str, approved_code_review_id: str
):
    resp = await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "Test Plan", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "generated"
    assert body["readiness_result"] is not None
    assert body["code_review_gate_result"] == "pass"
    assert body["output"] is not None
    assert body["diff_hash"] is not None
    assert body["diff_summary"] is not None


@pytest.mark.asyncio
async def test_generated_plan_has_readiness_ready(
    client: AsyncClient, user_token: str, approved_code_review_id: str
):
    resp = await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "Ready Plan", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    body = resp.json()
    assert body["readiness_result"] == "ready_for_test_authoring"


@pytest.mark.asyncio
async def test_generate_with_unapproved_review_fails(
    client: AsyncClient, user_token: str, unapproved_code_review_id: str
):
    resp = await client.post(
        f"/api/code-reviews/{unapproved_code_review_id}/test-plans/generate",
        json={"title": "Blocked Plan", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "failed"
    assert body["readiness_result"] == "blocked"
    assert body["error_message"] is not None


@pytest.mark.asyncio
async def test_generate_with_mismatched_diff_hash(
    client: AsyncClient, user_token: str, approved_code_review_id: str
):
    different_diff = """\
diff --git a/x.py b/x.py
--- a/x.py
+++ b/x.py
@@ -1,1 +1,2 @@
 original
+different content
"""
    resp = await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "Hash Mismatch", "diff_text": different_diff},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "failed"
    assert body["readiness_result"] == "blocked"
    assert "diff_hash" in body["error_message"]


@pytest.mark.asyncio
async def test_generate_with_nonexistent_review(
    client: AsyncClient, user_token: str
):
    resp = await client.post(
        "/api/code-reviews/nonexistent-id/test-plans/generate",
        json={"title": "Not Found", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_generate_empty_title_rejected(
    client: AsyncClient, user_token: str, approved_code_review_id: str
):
    resp = await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_generate_empty_diff_rejected(
    client: AsyncClient, user_token: str, approved_code_review_id: str
):
    resp = await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "No Diff", "diff_text": ""},
        headers=auth_header(user_token),
    )
    assert resp.status_code == 422


# --- List ---


@pytest.mark.asyncio
async def test_list_test_plans(
    client: AsyncClient, user_token: str, project_id: str, approved_code_review_id: str
):
    # Generate one plan
    await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "Plan for List", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/test-plans",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    plans = resp.json()
    assert len(plans) >= 1
    assert plans[0]["title"] == "Plan for List"


@pytest.mark.asyncio
async def test_list_plans_for_nonexistent_project(
    client: AsyncClient, user_token: str
):
    resp = await client.get(
        "/api/projects/nonexistent-id/test-plans",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 404


# --- Get Detail ---


@pytest.mark.asyncio
async def test_get_test_plan_detail(
    client: AsyncClient, user_token: str, approved_code_review_id: str
):
    gen = await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "Detail Plan", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    resp = await client.get(
        f"/api/test-plans/{plan_id}",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == plan_id
    assert body["title"] == "Detail Plan"
    assert body["output"] is not None


@pytest.mark.asyncio
async def test_get_nonexistent_plan(client: AsyncClient, user_token: str):
    resp = await client.get(
        "/api/test-plans/nonexistent-id",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 404


# --- Approve ---


@pytest.mark.asyncio
async def test_approve_generated_plan(
    client: AsyncClient, user_token: str, approved_code_review_id: str
):
    gen = await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "Approvable", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    resp = await client.post(
        f"/api/test-plans/{plan_id}/approve",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "approved"
    assert body["approved_at"] is not None


@pytest.mark.asyncio
async def test_approve_already_approved_fails(
    client: AsyncClient, user_token: str, approved_code_review_id: str
):
    gen = await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "Double Approve", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    await client.post(f"/api/test-plans/{plan_id}/approve", headers=auth_header(user_token))
    resp = await client.post(
        f"/api/test-plans/{plan_id}/approve",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_approve_failed_plan_fails(
    client: AsyncClient, user_token: str, unapproved_code_review_id: str
):
    gen = await client.post(
        f"/api/code-reviews/{unapproved_code_review_id}/test-plans/generate",
        json={"title": "Failed Plan", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    resp = await client.post(
        f"/api/test-plans/{plan_id}/approve",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 400


# --- Reject ---


@pytest.mark.asyncio
async def test_reject_generated_plan(
    client: AsyncClient, user_token: str, approved_code_review_id: str
):
    gen = await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "Rejectable", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    resp = await client.post(
        f"/api/test-plans/{plan_id}/reject",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "rejected"
    assert body["rejected_at"] is not None


@pytest.mark.asyncio
async def test_reject_already_approved_fails(
    client: AsyncClient, user_token: str, approved_code_review_id: str
):
    gen = await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "Approved then Reject", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    await client.post(f"/api/test-plans/{plan_id}/approve", headers=auth_header(user_token))
    resp = await client.post(
        f"/api/test-plans/{plan_id}/reject",
        headers=auth_header(user_token),
    )
    assert resp.status_code == 400


# --- No Auth ---


@pytest.mark.asyncio
async def test_generate_without_auth(client: AsyncClient, approved_code_review_id: str):
    resp = await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "No Auth", "diff_text": SIMPLE_DIFF},
    )
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_list_without_auth(client: AsyncClient):
    resp = await client.get("/api/projects/some-id/test-plans")
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_get_without_auth(client: AsyncClient):
    resp = await client.get("/api/test-plans/some-id")
    assert resp.status_code in (401, 403)


# --- Audit Logs ---


@pytest.mark.asyncio
async def test_generate_creates_audit_log(
    client: AsyncClient, user_token: str, project_id: str, approved_code_review_id: str
):
    await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "Audit Test", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/audit",
        headers=auth_header(user_token),
    )
    logs = resp.json()
    test_plan_logs = [l for l in logs if l["entity_type"] == "test_plan"]
    assert len(test_plan_logs) >= 1
    assert any(l["action"] == "created" for l in test_plan_logs)


@pytest.mark.asyncio
async def test_approve_creates_audit_log(
    client: AsyncClient, user_token: str, project_id: str, approved_code_review_id: str
):
    gen = await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "Audit Approve", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    await client.post(f"/api/test-plans/{plan_id}/approve", headers=auth_header(user_token))

    resp = await client.get(
        f"/api/projects/{project_id}/audit",
        headers=auth_header(user_token),
    )
    logs = resp.json()
    test_plan_logs = [l for l in logs if l["entity_type"] == "test_plan"]
    assert any(l["action"] == "approved" for l in test_plan_logs)


@pytest.mark.asyncio
async def test_reject_creates_audit_log(
    client: AsyncClient, user_token: str, project_id: str, approved_code_review_id: str
):
    gen = await client.post(
        f"/api/code-reviews/{approved_code_review_id}/test-plans/generate",
        json={"title": "Audit Reject", "diff_text": SIMPLE_DIFF},
        headers=auth_header(user_token),
    )
    plan_id = gen.json()["id"]
    await client.post(f"/api/test-plans/{plan_id}/reject", headers=auth_header(user_token))

    resp = await client.get(
        f"/api/projects/{project_id}/audit",
        headers=auth_header(user_token),
    )
    logs = resp.json()
    test_plan_logs = [l for l in logs if l["entity_type"] == "test_plan"]
    assert any(l["action"] == "rejected" for l in test_plan_logs)
