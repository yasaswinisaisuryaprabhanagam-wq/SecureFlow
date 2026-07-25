"""API tests for hardening."""

import json
import pytest
from httpx import AsyncClient
from tests.conftest import auth_header, create_user_and_token

pytestmark = pytest.mark.asyncio


async def _create_project(client, token):
    resp = await client.post("/api/projects", json={"name": "Hardening Test"}, headers=auth_header(token))
    return resp.json()["id"]


async def test_unauthenticated_blocked(client: AsyncClient):
    resp = await client.get("/api/projects/fake/hardening")
    assert resp.status_code == 403


async def test_can_view_posture(client: AsyncClient):
    token = await create_user_and_token(client, "hard1@test.com")
    pid = await _create_project(client, token)
    resp = await client.get(f"/api/projects/{pid}/hardening", headers=auth_header(token))
    assert resp.status_code == 200
    data = resp.json()
    assert data["overall_status"] == "healthy"
    assert len(data["checks"]) >= 10


async def test_cross_user_blocked(client: AsyncClient):
    t1 = await create_user_and_token(client, "hard2@test.com")
    t2 = await create_user_and_token(client, "hard3@test.com")
    pid = await _create_project(client, t1)
    resp = await client.get(f"/api/projects/{pid}/hardening", headers=auth_header(t2))
    assert resp.status_code == 404


async def test_can_generate(client: AsyncClient):
    token = await create_user_and_token(client, "hard4@test.com")
    pid = await _create_project(client, token)
    resp = await client.post(f"/api/projects/{pid}/hardening/generate", json={"title": "Final Report"}, headers=auth_header(token))
    assert resp.status_code == 201
    assert resp.json()["status"] == "generated"


async def test_can_list(client: AsyncClient):
    token = await create_user_and_token(client, "hard5@test.com")
    pid = await _create_project(client, token)
    await client.post(f"/api/projects/{pid}/hardening/generate", json={"title": "S1"}, headers=auth_header(token))
    resp = await client.get(f"/api/projects/{pid}/hardening/snapshots", headers=auth_header(token))
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


async def test_can_view_snapshot(client: AsyncClient):
    token = await create_user_and_token(client, "hard6@test.com")
    pid = await _create_project(client, token)
    r = await client.post(f"/api/projects/{pid}/hardening/generate", json={"title": "S2"}, headers=auth_header(token))
    sid = r.json()["id"]
    resp = await client.get(f"/api/hardening/snapshots/{sid}", headers=auth_header(token))
    assert resp.status_code == 200


async def test_cross_user_snapshot_blocked(client: AsyncClient):
    t1 = await create_user_and_token(client, "hard7@test.com")
    t2 = await create_user_and_token(client, "hard8@test.com")
    pid = await _create_project(client, t1)
    r = await client.post(f"/api/projects/{pid}/hardening/generate", json={"title": "S3"}, headers=auth_header(t1))
    sid = r.json()["id"]
    resp = await client.get(f"/api/hardening/snapshots/{sid}", headers=auth_header(t2))
    assert resp.status_code == 404


async def test_can_archive(client: AsyncClient):
    token = await create_user_and_token(client, "hard9@test.com")
    pid = await _create_project(client, token)
    r = await client.post(f"/api/projects/{pid}/hardening/generate", json={"title": "S4"}, headers=auth_header(token))
    sid = r.json()["id"]
    resp = await client.post(f"/api/hardening/snapshots/{sid}/archive", headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.json()["status"] == "archived"


async def test_can_export(client: AsyncClient):
    token = await create_user_and_token(client, "hard10@test.com")
    pid = await _create_project(client, token)
    resp = await client.get(f"/api/projects/{pid}/hardening/report", headers=auth_header(token))
    assert resp.status_code == 200
    assert "checks" in resp.json()


async def test_no_secrets(client: AsyncClient):
    token = await create_user_and_token(client, "hard11@test.com")
    pid = await _create_project(client, token)
    resp = await client.get(f"/api/projects/{pid}/hardening", headers=auth_header(token))
    data_str = json.dumps(resp.json())
    assert "api_key" not in data_str.lower()
    assert "change-me" not in data_str


async def test_audit_log_for_generation(client: AsyncClient):
    token = await create_user_and_token(client, "hard12@test.com")
    pid = await _create_project(client, token)
    await client.post(f"/api/projects/{pid}/hardening/generate", json={"title": "Audit"}, headers=auth_header(token))
    resp = await client.get(f"/api/projects/{pid}/audit", headers=auth_header(token))
    logs = [l for l in resp.json() if l["entity_type"] == "hardening"]
    assert any(l["action"] == "created" for l in logs)


async def test_checks_deterministic(client: AsyncClient):
    token = await create_user_and_token(client, "hard13@test.com")
    pid = await _create_project(client, token)
    r1 = await client.get(f"/api/projects/{pid}/hardening", headers=auth_header(token))
    r2 = await client.get(f"/api/projects/{pid}/hardening", headers=auth_header(token))
    assert r1.json()["overall_status"] == r2.json()["overall_status"]
    assert len(r1.json()["checks"]) == len(r2.json()["checks"])
