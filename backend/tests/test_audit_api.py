"""Tests for audit log API endpoints."""

import json

import pytest

from tests.conftest import auth_header, create_user_and_token


@pytest.mark.asyncio
async def test_project_creation_audit(client):
    token = await create_user_and_token(client)
    pr = await client.post("/api/projects", json={"name": "P1"}, headers=auth_header(token))
    pid = pr.json()["id"]
    resp = await client.get(f"/api/projects/{pid}/audit", headers=auth_header(token))
    assert resp.status_code == 200
    logs = resp.json()
    assert len(logs) >= 1
    assert logs[0]["entity_type"] == "project"
    assert logs[0]["action"] == "created"


@pytest.mark.asyncio
async def test_work_item_creation_audit(client):
    token = await create_user_and_token(client)
    pr = await client.post("/api/projects", json={"name": "P1"}, headers=auth_header(token))
    pid = pr.json()["id"]
    await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "story", "title": "S1"},
        headers=auth_header(token),
    )
    resp = await client.get(f"/api/projects/{pid}/audit", headers=auth_header(token))
    logs = resp.json()
    actions = [l["action"] for l in logs]
    assert "created" in actions
    entity_types = [l["entity_type"] for l in logs]
    assert "work_item" in entity_types


@pytest.mark.asyncio
async def test_status_change_audit(client):
    token = await create_user_and_token(client)
    pr = await client.post("/api/projects", json={"name": "P1"}, headers=auth_header(token))
    pid = pr.json()["id"]
    wi = await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "story", "title": "S1"},
        headers=auth_header(token),
    )
    wid = wi.json()["id"]
    await client.patch(
        f"/api/work-items/{wid}",
        json={"status": "in_development"},
        headers=auth_header(token),
    )
    resp = await client.get(f"/api/projects/{pid}/audit", headers=auth_header(token))
    logs = resp.json()
    status_logs = [l for l in logs if l["action"] == "status_changed"]
    assert len(status_logs) >= 1
    meta = json.loads(status_logs[0]["metadata_json"])
    assert meta["old_status"] == "planned"
    assert meta["new_status"] == "in_development"


@pytest.mark.asyncio
async def test_acceptance_criterion_creation_audit(client):
    token = await create_user_and_token(client)
    pr = await client.post("/api/projects", json={"name": "P1"}, headers=auth_header(token))
    pid = pr.json()["id"]
    wi = await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "story", "title": "S1"},
        headers=auth_header(token),
    )
    wid = wi.json()["id"]
    await client.post(
        f"/api/work-items/{wid}/acceptance-criteria",
        json={"text": "AC1"},
        headers=auth_header(token),
    )
    resp = await client.get(f"/api/projects/{pid}/audit", headers=auth_header(token))
    entity_types = [l["entity_type"] for l in resp.json()]
    assert "acceptance_criterion" in entity_types


@pytest.mark.asyncio
async def test_security_requirement_creation_audit(client):
    token = await create_user_and_token(client)
    pr = await client.post("/api/projects", json={"name": "P1"}, headers=auth_header(token))
    pid = pr.json()["id"]
    wi = await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "story", "title": "S1"},
        headers=auth_header(token),
    )
    wid = wi.json()["id"]
    await client.post(
        f"/api/work-items/{wid}/security-requirements",
        json={"category": "authorization", "requirement": "Owner-only access"},
        headers=auth_header(token),
    )
    resp = await client.get(f"/api/projects/{pid}/audit", headers=auth_header(token))
    entity_types = [l["entity_type"] for l in resp.json()]
    assert "security_requirement" in entity_types


@pytest.mark.asyncio
async def test_cannot_view_other_user_audit(client):
    token_a = await create_user_and_token(client, "a@test.com")
    token_b = await create_user_and_token(client, "b@test.com")
    pr = await client.post("/api/projects", json={"name": "A's"}, headers=auth_header(token_a))
    pid = pr.json()["id"]
    resp = await client.get(f"/api/projects/{pid}/audit", headers=auth_header(token_b))
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_audit_does_not_expose_sensitive_values(client):
    token = await create_user_and_token(client)
    pr = await client.post("/api/projects", json={"name": "P1"}, headers=auth_header(token))
    pid = pr.json()["id"]
    resp = await client.get(f"/api/projects/{pid}/audit", headers=auth_header(token))
    for log in resp.json():
        if log["metadata_json"]:
            meta = log["metadata_json"].lower()
            assert "password" not in meta
            assert "secret" not in meta
            assert "token" not in meta
