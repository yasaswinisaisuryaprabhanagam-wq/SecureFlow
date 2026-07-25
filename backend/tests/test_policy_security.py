"""Cross-user security tests for policy engine."""

import pytest
from httpx import AsyncClient
from tests.conftest import auth_header, create_user_and_token

pytestmark = pytest.mark.asyncio


async def _setup(client: AsyncClient):
    t1 = await create_user_and_token(client, "polsec1@test.com")
    t2 = await create_user_and_token(client, "polsec2@test.com")
    resp = await client.post("/api/projects", json={"name": "Sec Policy"}, headers=auth_header(t1))
    pid = resp.json()["id"]
    return t1, t2, pid


async def test_cross_user_posture_blocked(client: AsyncClient):
    _, t2, pid = await _setup(client)
    resp = await client.get(f"/api/projects/{pid}/policy", headers=auth_header(t2))
    assert resp.status_code == 404


async def test_cross_user_evaluate_blocked(client: AsyncClient):
    _, t2, pid = await _setup(client)
    resp = await client.post(f"/api/projects/{pid}/policy/evaluate", json={
        "action_name": "test", "resource_type": "test",
    }, headers=auth_header(t2))
    assert resp.status_code == 404


async def test_cross_user_decisions_blocked(client: AsyncClient):
    _, t2, pid = await _setup(client)
    resp = await client.get(f"/api/projects/{pid}/policy/decisions", headers=auth_header(t2))
    assert resp.status_code == 404


async def test_cross_user_decision_detail_blocked(client: AsyncClient):
    t1, t2, pid = await _setup(client)
    await client.post(f"/api/projects/{pid}/policy/evaluate", json={
        "action_name": "test", "resource_type": "test",
    }, headers=auth_header(t1))
    decisions = await client.get(f"/api/projects/{pid}/policy/decisions", headers=auth_header(t1))
    if decisions.json():
        did = decisions.json()[0]["id"]
        resp = await client.get(f"/api/policy/decisions/{did}", headers=auth_header(t2))
        assert resp.status_code == 404
