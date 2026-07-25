"""Cross-user security tests for agent execution."""

import pytest
from httpx import AsyncClient
from tests.conftest import auth_header, create_user_and_token

pytestmark = pytest.mark.asyncio


async def _setup(client: AsyncClient):
    t1 = await create_user_and_token(client, "secexe1@test.com")
    t2 = await create_user_and_token(client, "secexe2@test.com")
    resp = await client.post(
        "/api/projects",
        json={"name": "Secure Exec"},
        headers=auth_header(t1),
    )
    pid = resp.json()["id"]
    r = await client.post(
        f"/api/projects/{pid}/agent-execution/requests/propose",
        json={"title": "PD", "action_type": "generate_planning_draft"},
        headers=auth_header(t1),
    )
    rid = r.json()["id"]
    return t1, t2, pid, rid


async def test_cross_user_view_blocked(client: AsyncClient):
    _, t2, _, rid = await _setup(client)
    resp = await client.get(
        f"/api/agent-execution/requests/{rid}",
        headers=auth_header(t2),
    )
    assert resp.status_code == 404


async def test_cross_user_list_empty(client: AsyncClient):
    _, t2, pid, _ = await _setup(client)
    resp = await client.get(
        f"/api/projects/{pid}/agent-execution/requests",
        headers=auth_header(t2),
    )
    assert resp.status_code == 200
    assert resp.json() == []


async def test_cross_user_approve_blocked(client: AsyncClient):
    _, t2, _, rid = await _setup(client)
    resp = await client.post(
        f"/api/agent-execution/requests/{rid}/approve",
        headers=auth_header(t2),
    )
    assert resp.status_code == 404


async def test_cross_user_reject_blocked(client: AsyncClient):
    _, t2, _, rid = await _setup(client)
    resp = await client.post(
        f"/api/agent-execution/requests/{rid}/reject",
        json={"reason": "hack"},
        headers=auth_header(t2),
    )
    assert resp.status_code == 404


async def test_cross_user_execute_blocked(client: AsyncClient):
    _, t2, _, rid = await _setup(client)
    resp = await client.post(
        f"/api/agent-execution/requests/{rid}/execute",
        json={},
        headers=auth_header(t2),
    )
    assert resp.status_code == 404


async def test_cross_user_cancel_blocked(client: AsyncClient):
    _, t2, _, rid = await _setup(client)
    resp = await client.post(
        f"/api/agent-execution/requests/{rid}/cancel",
        headers=auth_header(t2),
    )
    assert resp.status_code == 404


async def test_cross_user_update_inputs_blocked(client: AsyncClient):
    _, t2, _, rid = await _setup(client)
    resp = await client.patch(
        f"/api/agent-execution/requests/{rid}/inputs",
        json={"inputs": {"title": "Hacked"}},
        headers=auth_header(t2),
    )
    assert resp.status_code == 404
