"""API tests for operations dashboard."""

import json
import pytest
from httpx import AsyncClient
from tests.conftest import auth_header, create_user_and_token

pytestmark = pytest.mark.asyncio


async def _create_project(client, token):
    resp = await client.post("/api/projects", json={"name": "Ops Test"}, headers=auth_header(token))
    return resp.json()["id"]


async def test_unauthenticated_blocked(client: AsyncClient):
    resp = await client.get("/api/projects/fake/operations-dashboard")
    assert resp.status_code == 403


async def test_can_view_dashboard(client: AsyncClient):
    token = await create_user_and_token(client, "ops1@test.com")
    pid = await _create_project(client, token)
    resp = await client.get(f"/api/projects/{pid}/operations-dashboard", headers=auth_header(token))
    assert resp.status_code == 200
    data = resp.json()
    assert data["project_id"] == pid
    assert "health" in data
    assert "metrics" in data
    assert "compliance" in data


async def test_cross_user_blocked(client: AsyncClient):
    t1 = await create_user_and_token(client, "ops2@test.com")
    t2 = await create_user_and_token(client, "ops3@test.com")
    pid = await _create_project(client, t1)
    resp = await client.get(f"/api/projects/{pid}/operations-dashboard", headers=auth_header(t2))
    assert resp.status_code == 404


async def test_can_generate_snapshot(client: AsyncClient):
    token = await create_user_and_token(client, "ops4@test.com")
    pid = await _create_project(client, token)
    resp = await client.post(f"/api/projects/{pid}/operations-dashboard/generate",
                              json={"title": "Weekly Report"}, headers=auth_header(token))
    assert resp.status_code == 201
    assert resp.json()["status"] == "generated"


async def test_can_list_snapshots(client: AsyncClient):
    token = await create_user_and_token(client, "ops5@test.com")
    pid = await _create_project(client, token)
    await client.post(f"/api/projects/{pid}/operations-dashboard/generate",
                       json={"title": "S1"}, headers=auth_header(token))
    resp = await client.get(f"/api/projects/{pid}/operations-dashboard/snapshots", headers=auth_header(token))
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


async def test_can_view_snapshot(client: AsyncClient):
    token = await create_user_and_token(client, "ops6@test.com")
    pid = await _create_project(client, token)
    r = await client.post(f"/api/projects/{pid}/operations-dashboard/generate",
                           json={"title": "S2"}, headers=auth_header(token))
    sid = r.json()["id"]
    resp = await client.get(f"/api/operations-dashboard/snapshots/{sid}", headers=auth_header(token))
    assert resp.status_code == 200


async def test_cross_user_snapshot_blocked(client: AsyncClient):
    t1 = await create_user_and_token(client, "ops7@test.com")
    t2 = await create_user_and_token(client, "ops8@test.com")
    pid = await _create_project(client, t1)
    r = await client.post(f"/api/projects/{pid}/operations-dashboard/generate",
                           json={"title": "S3"}, headers=auth_header(t1))
    sid = r.json()["id"]
    resp = await client.get(f"/api/operations-dashboard/snapshots/{sid}", headers=auth_header(t2))
    assert resp.status_code == 404


async def test_can_archive_snapshot(client: AsyncClient):
    token = await create_user_and_token(client, "ops9@test.com")
    pid = await _create_project(client, token)
    r = await client.post(f"/api/projects/{pid}/operations-dashboard/generate",
                           json={"title": "S4"}, headers=auth_header(token))
    sid = r.json()["id"]
    resp = await client.post(f"/api/operations-dashboard/snapshots/{sid}/archive", headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.json()["status"] == "archived"


async def test_can_export(client: AsyncClient):
    token = await create_user_and_token(client, "ops10@test.com")
    pid = await _create_project(client, token)
    resp = await client.get(f"/api/projects/{pid}/operations-dashboard/export", headers=auth_header(token))
    assert resp.status_code == 200
    assert "metrics" in resp.json()


async def test_no_secrets(client: AsyncClient):
    token = await create_user_and_token(client, "ops11@test.com")
    pid = await _create_project(client, token)
    resp = await client.get(f"/api/projects/{pid}/operations-dashboard", headers=auth_header(token))
    data_str = json.dumps(resp.json())
    assert "api_key" not in data_str.lower()
    assert "change-me" not in data_str


async def test_no_raw_prompts(client: AsyncClient):
    token = await create_user_and_token(client, "ops12@test.com")
    pid = await _create_project(client, token)
    resp = await client.get(f"/api/projects/{pid}/operations-dashboard", headers=auth_header(token))
    data_str = json.dumps(resp.json())
    assert "system_prompt" not in data_str.lower()


async def test_audit_log_for_generation(client: AsyncClient):
    token = await create_user_and_token(client, "ops13@test.com")
    pid = await _create_project(client, token)
    await client.post(f"/api/projects/{pid}/operations-dashboard/generate",
                       json={"title": "Audit Test"}, headers=auth_header(token))
    resp = await client.get(f"/api/projects/{pid}/audit", headers=auth_header(token))
    logs = [l for l in resp.json() if l["entity_type"] == "operations_dashboard"]
    assert any(l["action"] == "created" for l in logs)


async def test_audit_log_for_archive(client: AsyncClient):
    token = await create_user_and_token(client, "ops14@test.com")
    pid = await _create_project(client, token)
    r = await client.post(f"/api/projects/{pid}/operations-dashboard/generate",
                           json={"title": "Arc"}, headers=auth_header(token))
    sid = r.json()["id"]
    await client.post(f"/api/operations-dashboard/snapshots/{sid}/archive", headers=auth_header(token))
    resp = await client.get(f"/api/projects/{pid}/audit", headers=auth_header(token))
    logs = [l for l in resp.json() if l["entity_type"] == "operations_dashboard"]
    assert any(l["action"] == "archived" for l in logs)


async def test_metrics_deterministic(client: AsyncClient):
    token = await create_user_and_token(client, "ops15@test.com")
    pid = await _create_project(client, token)
    r1 = await client.get(f"/api/projects/{pid}/operations-dashboard", headers=auth_header(token))
    r2 = await client.get(f"/api/projects/{pid}/operations-dashboard", headers=auth_header(token))
    assert r1.json()["metrics"] == r2.json()["metrics"]


async def test_compliance_deterministic(client: AsyncClient):
    token = await create_user_and_token(client, "ops16@test.com")
    pid = await _create_project(client, token)
    r1 = await client.get(f"/api/projects/{pid}/operations-dashboard", headers=auth_header(token))
    r2 = await client.get(f"/api/projects/{pid}/operations-dashboard", headers=auth_header(token))
    assert r1.json()["compliance"]["overall_status"] == r2.json()["compliance"]["overall_status"]
