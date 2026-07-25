"""Cross-user security tests for observability."""

import pytest
from httpx import AsyncClient
from tests.conftest import auth_header, create_user_and_token

pytestmark = pytest.mark.asyncio


async def _setup(client: AsyncClient):
    t1 = await create_user_and_token(client, "obsec1@test.com")
    t2 = await create_user_and_token(client, "obsec2@test.com")
    resp = await client.post("/api/projects", json={"name": "Sec Obs"}, headers=auth_header(t1))
    pid = resp.json()["id"]

    r = await client.post(
        f"/api/projects/{pid}/agent-execution/requests/propose",
        json={"title": "PD", "action_type": "generate_planning_draft"},
        headers=auth_header(t1),
    )
    rid = r.json()["id"]
    return t1, t2, pid, rid


async def test_cross_user_observability_blocked(client: AsyncClient):
    _, t2, pid, _ = await _setup(client)
    resp = await client.get(f"/api/projects/{pid}/agent-execution/observability", headers=auth_header(t2))
    assert resp.status_code == 404


async def test_cross_user_events_blocked(client: AsyncClient):
    _, t2, pid, _ = await _setup(client)
    resp = await client.get(f"/api/projects/{pid}/agent-execution/events", headers=auth_header(t2))
    assert resp.status_code == 404


async def test_cross_user_metrics_blocked(client: AsyncClient):
    _, t2, pid, _ = await _setup(client)
    resp = await client.get(f"/api/projects/{pid}/agent-execution/metrics", headers=auth_header(t2))
    assert resp.status_code == 404


async def test_cross_user_timeline_blocked(client: AsyncClient):
    _, t2, pid, rid = await _setup(client)
    resp = await client.get(f"/api/projects/{pid}/agent-execution/requests/{rid}/timeline", headers=auth_header(t2))
    assert resp.status_code == 404


async def test_cross_user_event_detail_blocked(client: AsyncClient):
    t1, t2, pid, _ = await _setup(client)
    events_resp = await client.get(f"/api/projects/{pid}/agent-execution/events", headers=auth_header(t1))
    events = events_resp.json()
    if events:
        ev_id = events[0]["event_id"]
        resp = await client.get(f"/api/agent-execution/events/{ev_id}", headers=auth_header(t2))
        assert resp.status_code == 404
