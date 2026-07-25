"""API integration tests for deployment execution governance."""

import json
import pytest
from httpx import AsyncClient
from tests.conftest import auth_header, create_user_and_token

pytestmark = pytest.mark.asyncio


async def _create_project(client, token):
    resp = await client.post("/api/projects", json={"name": "Deploy Gov Test"}, headers=auth_header(token))
    return resp.json()["id"]


async def test_unauthenticated_blocked(client: AsyncClient):
    resp = await client.get("/api/projects/fake/deployment-execution")
    assert resp.status_code == 403


async def test_can_view_posture(client: AsyncClient):
    token = await create_user_and_token(client, "dep1@test.com")
    pid = await _create_project(client, token)
    resp = await client.get(f"/api/projects/{pid}/deployment-execution", headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.json()["eligibility_status"] == "ineligible"


async def test_cross_user_blocked(client: AsyncClient):
    t1 = await create_user_and_token(client, "dep2@test.com")
    t2 = await create_user_and_token(client, "dep3@test.com")
    pid = await _create_project(client, t1)
    resp = await client.get(f"/api/projects/{pid}/deployment-execution", headers=auth_header(t2))
    assert resp.status_code == 404


async def test_can_propose(client: AsyncClient):
    token = await create_user_and_token(client, "dep4@test.com")
    pid = await _create_project(client, token)
    resp = await client.post(f"/api/projects/{pid}/deployment-execution/propose", json={
        "title": "Deploy v1", "target_environment": "staging", "release_version": "1.0.0",
    }, headers=auth_header(token))
    assert resp.status_code == 201
    assert resp.json()["eligibility_status"] == "ineligible"


async def test_cross_user_propose_blocked(client: AsyncClient):
    t1 = await create_user_and_token(client, "dep5@test.com")
    t2 = await create_user_and_token(client, "dep6@test.com")
    pid = await _create_project(client, t1)
    resp = await client.post(f"/api/projects/{pid}/deployment-execution/propose", json={
        "title": "X", "target_environment": "local", "release_version": "0.1",
    }, headers=auth_header(t2))
    assert resp.status_code == 404


async def test_can_list(client: AsyncClient):
    token = await create_user_and_token(client, "dep7@test.com")
    pid = await _create_project(client, token)
    await client.post(f"/api/projects/{pid}/deployment-execution/propose", json={
        "title": "D1", "target_environment": "local", "release_version": "1.0",
    }, headers=auth_header(token))
    resp = await client.get(f"/api/projects/{pid}/deployment-execution/proposals", headers=auth_header(token))
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


async def test_can_view_detail(client: AsyncClient):
    token = await create_user_and_token(client, "dep8@test.com")
    pid = await _create_project(client, token)
    r = await client.post(f"/api/projects/{pid}/deployment-execution/propose", json={
        "title": "D1", "target_environment": "local", "release_version": "1.0",
    }, headers=auth_header(token))
    prop_id = r.json()["id"]
    resp = await client.get(f"/api/deployment-execution/proposals/{prop_id}", headers=auth_header(token))
    assert resp.status_code == 200


async def test_cross_user_detail_blocked(client: AsyncClient):
    t1 = await create_user_and_token(client, "dep9@test.com")
    t2 = await create_user_and_token(client, "dep10@test.com")
    pid = await _create_project(client, t1)
    r = await client.post(f"/api/projects/{pid}/deployment-execution/propose", json={
        "title": "D1", "target_environment": "local", "release_version": "1.0",
    }, headers=auth_header(t1))
    prop_id = r.json()["id"]
    resp = await client.get(f"/api/deployment-execution/proposals/{prop_id}", headers=auth_header(t2))
    assert resp.status_code == 404


async def test_ineligible_cannot_approve(client: AsyncClient):
    token = await create_user_and_token(client, "dep11@test.com")
    pid = await _create_project(client, token)
    r = await client.post(f"/api/projects/{pid}/deployment-execution/propose", json={
        "title": "D1", "target_environment": "local", "release_version": "1.0",
    }, headers=auth_header(token))
    prop_id = r.json()["id"]
    resp = await client.post(f"/api/deployment-execution/proposals/{prop_id}/approve", headers=auth_header(token))
    assert resp.status_code == 400


async def test_can_reject(client: AsyncClient):
    token = await create_user_and_token(client, "dep12@test.com")
    pid = await _create_project(client, token)
    r = await client.post(f"/api/projects/{pid}/deployment-execution/propose", json={
        "title": "D1", "target_environment": "local", "release_version": "1.0",
    }, headers=auth_header(token))
    prop_id = r.json()["id"]
    resp = await client.post(f"/api/deployment-execution/proposals/{prop_id}/reject", json={"reason": "not ready"}, headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.json()["status"] == "rejected"


async def test_can_cancel(client: AsyncClient):
    token = await create_user_and_token(client, "dep13@test.com")
    pid = await _create_project(client, token)
    r = await client.post(f"/api/projects/{pid}/deployment-execution/propose", json={
        "title": "D1", "target_environment": "local", "release_version": "1.0",
    }, headers=auth_header(token))
    prop_id = r.json()["id"]
    resp = await client.post(f"/api/deployment-execution/proposals/{prop_id}/cancel", headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.json()["status"] == "cancelled"


async def test_history_returned(client: AsyncClient):
    token = await create_user_and_token(client, "dep14@test.com")
    pid = await _create_project(client, token)
    await client.post(f"/api/projects/{pid}/deployment-execution/propose", json={
        "title": "D1", "target_environment": "local", "release_version": "1.0",
    }, headers=auth_header(token))
    resp = await client.get(f"/api/projects/{pid}/deployment-execution/history", headers=auth_header(token))
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


async def test_audit_log_created(client: AsyncClient):
    token = await create_user_and_token(client, "dep15@test.com")
    pid = await _create_project(client, token)
    await client.post(f"/api/projects/{pid}/deployment-execution/propose", json={
        "title": "D1", "target_environment": "local", "release_version": "1.0",
    }, headers=auth_header(token))
    resp = await client.get(f"/api/projects/{pid}/audit", headers=auth_header(token))
    logs = [l for l in resp.json() if l["entity_type"] == "deployment_execution_governance"]
    assert any(l["action"] == "created" for l in logs)


async def test_no_secrets_in_response(client: AsyncClient):
    token = await create_user_and_token(client, "dep16@test.com")
    pid = await _create_project(client, token)
    resp = await client.get(f"/api/projects/{pid}/deployment-execution", headers=auth_header(token))
    data_str = json.dumps(resp.json())
    assert "api_key" not in data_str.lower()
    assert "change-me" not in data_str
