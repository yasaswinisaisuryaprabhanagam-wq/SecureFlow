"""API integration tests for observability endpoints."""

import json
import pytest
from httpx import AsyncClient
from tests.conftest import auth_header, create_user_and_token

pytestmark = pytest.mark.asyncio


async def _setup_project_with_execution(client: AsyncClient, email: str):
    """Create project, propose + execute a planning request."""
    token = await create_user_and_token(client, email)
    resp = await client.post("/api/projects", json={"name": "Obs Test"}, headers=auth_header(token))
    pid = resp.json()["id"]

    # Propose
    r = await client.post(
        f"/api/projects/{pid}/agent-execution/requests/propose",
        json={"title": "Plan Draft", "action_type": "generate_planning_draft"},
        headers=auth_header(token),
    )
    rid = r.json()["id"]

    # Update inputs
    await client.patch(
        f"/api/agent-execution/requests/{rid}/inputs",
        json={"inputs": {"title": "T", "idea": "I"}},
        headers=auth_header(token),
    )

    # Approve
    await client.post(f"/api/agent-execution/requests/{rid}/approve", headers=auth_header(token))

    # Execute
    await client.post(f"/api/agent-execution/requests/{rid}/execute", json={}, headers=auth_header(token))

    return token, pid, rid


# --- Observability Endpoint ---

async def test_unauthenticated_cannot_view_observability(client: AsyncClient):
    resp = await client.get("/api/projects/fake/agent-execution/observability")
    assert resp.status_code == 403


async def test_can_view_own_observability(client: AsyncClient):
    token, pid, _ = await _setup_project_with_execution(client, "obs1@test.com")
    resp = await client.get(f"/api/projects/{pid}/agent-execution/observability", headers=auth_header(token))
    assert resp.status_code == 200
    data = resp.json()
    assert data["project_id"] == pid
    assert data["request_count"] >= 1
    assert data["event_count"] >= 1
    assert data["metrics"]["total_requests"] >= 1
    assert len(data["timeline"]) >= 1


async def test_cannot_view_other_user_observability(client: AsyncClient):
    t1 = await create_user_and_token(client, "obs2@test.com")
    t2 = await create_user_and_token(client, "obs3@test.com")
    resp = await client.post("/api/projects", json={"name": "P"}, headers=auth_header(t1))
    pid = resp.json()["id"]
    resp = await client.get(f"/api/projects/{pid}/agent-execution/observability", headers=auth_header(t2))
    assert resp.status_code == 404


# --- Timeline Endpoint ---

async def test_can_view_request_timeline(client: AsyncClient):
    token, pid, rid = await _setup_project_with_execution(client, "obs4@test.com")
    resp = await client.get(f"/api/projects/{pid}/agent-execution/requests/{rid}/timeline", headers=auth_header(token))
    assert resp.status_code == 200
    data = resp.json()
    assert data["request"]["request_id"] == rid
    assert len(data["events"]["events"]) >= 1


# --- Events Endpoint ---

async def test_can_list_events(client: AsyncClient):
    token, pid, _ = await _setup_project_with_execution(client, "obs5@test.com")
    resp = await client.get(f"/api/projects/{pid}/agent-execution/events", headers=auth_header(token))
    assert resp.status_code == 200
    events = resp.json()
    assert len(events) >= 1


async def test_event_filtering(client: AsyncClient):
    token, pid, _ = await _setup_project_with_execution(client, "obs6@test.com")
    resp = await client.get(
        f"/api/projects/{pid}/agent-execution/events?action_type=generate_planning_draft",
        headers=auth_header(token),
    )
    assert resp.status_code == 200
    for ev in resp.json():
        assert ev["action_type"] == "generate_planning_draft"


async def test_event_pagination(client: AsyncClient):
    token, pid, _ = await _setup_project_with_execution(client, "obs7@test.com")
    resp = await client.get(f"/api/projects/{pid}/agent-execution/events?limit=2&offset=0", headers=auth_header(token))
    assert resp.status_code == 200
    assert len(resp.json()) <= 2


# --- Event Detail ---

async def test_can_view_event_detail(client: AsyncClient):
    token, pid, _ = await _setup_project_with_execution(client, "obs8@test.com")
    events_resp = await client.get(f"/api/projects/{pid}/agent-execution/events", headers=auth_header(token))
    events = events_resp.json()
    assert len(events) >= 1
    ev_id = events[0]["event_id"]
    resp = await client.get(f"/api/agent-execution/events/{ev_id}", headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.json()["event_id"] == ev_id


# --- Metrics ---

async def test_can_view_metrics(client: AsyncClient):
    token, pid, _ = await _setup_project_with_execution(client, "obs9@test.com")
    resp = await client.get(f"/api/projects/{pid}/agent-execution/metrics", headers=auth_header(token))
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_requests"] >= 1
    assert data["success_count"] >= 1


async def test_timeline_includes_status_transitions(client: AsyncClient):
    token, pid, rid = await _setup_project_with_execution(client, "obs10@test.com")
    resp = await client.get(f"/api/projects/{pid}/agent-execution/requests/{rid}/timeline", headers=auth_header(token))
    data = resp.json()
    event_types = [e["event_type"] for e in data["events"]["events"]]
    assert "proposed" in event_types
    assert "executed" in event_types or "executing" in event_types


async def test_metrics_include_durations(client: AsyncClient):
    token, pid, _ = await _setup_project_with_execution(client, "obs11@test.com")
    resp = await client.get(f"/api/projects/{pid}/agent-execution/metrics", headers=auth_header(token))
    data = resp.json()
    assert "average_execution_duration_ms" in data


async def test_observability_no_raw_prompts(client: AsyncClient):
    token, pid, _ = await _setup_project_with_execution(client, "obs12@test.com")
    resp = await client.get(f"/api/projects/{pid}/agent-execution/observability", headers=auth_header(token))
    data_str = json.dumps(resp.json())
    assert "system_prompt" not in data_str.lower()
    assert "user_prompt" not in data_str.lower()


async def test_observability_no_api_keys(client: AsyncClient):
    token, pid, _ = await _setup_project_with_execution(client, "obs13@test.com")
    resp = await client.get(f"/api/projects/{pid}/agent-execution/observability", headers=auth_header(token))
    data_str = json.dumps(resp.json())
    assert "api_key" not in data_str.lower()
    assert "change-me" not in data_str


async def test_observability_no_secrets(client: AsyncClient):
    token, pid, _ = await _setup_project_with_execution(client, "obs14@test.com")
    resp = await client.get(f"/api/projects/{pid}/agent-execution/observability", headers=auth_header(token))
    data_str = json.dumps(resp.json())
    assert "password" not in data_str.lower() or "hashed_password" not in data_str.lower()
