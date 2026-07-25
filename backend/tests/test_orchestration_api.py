"""API integration tests for orchestration endpoints."""

import json

import pytest
from httpx import AsyncClient

from tests.conftest import auth_header, create_user_and_token

pytestmark = pytest.mark.asyncio


async def _create_project(client: AsyncClient, token: str) -> str:
    resp = await client.post(
        "/api/projects",
        json={"name": "Orchestration Test", "description": "Test project"},
        headers=auth_header(token),
    )
    assert resp.status_code == 201
    return resp.json()["id"]


# --- Get Orchestration State ---

async def test_unauthenticated_cannot_get_state(client: AsyncClient):
    resp = await client.get("/api/projects/fake-id/orchestration/state")
    assert resp.status_code == 403


async def test_authenticated_can_get_own_state(client: AsyncClient):
    token = await create_user_and_token(client)
    project_id = await _create_project(client, token)
    resp = await client.get(
        f"/api/projects/{project_id}/orchestration/state",
        headers=auth_header(token),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["current_stage"] == "planning_needed"
    assert data["lifecycle_status"] == "not_started"
    assert data["gate_result"] == "can_continue"
    assert data["next_action_type"] == "generate_planning_draft"
    assert data["completion_percent"] == 0
    assert len(data["stage_results"]) == 8
    assert "canonical_chain" in data


async def test_cannot_get_other_users_state(client: AsyncClient):
    token1 = await create_user_and_token(client, "user1@test.com")
    token2 = await create_user_and_token(client, "user2@test.com")
    project_id = await _create_project(client, token1)
    resp = await client.get(
        f"/api/projects/{project_id}/orchestration/state",
        headers=auth_header(token2),
    )
    assert resp.status_code == 404


# --- Generate Snapshot ---

async def test_generate_snapshot(client: AsyncClient):
    token = await create_user_and_token(client, "gen@test.com")
    project_id = await _create_project(client, token)
    resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "SDLC Status Check"},
        headers=auth_header(token),
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "SDLC Status Check"
    assert data["status"] == "generated"
    assert data["current_stage"] == "planning_needed"
    assert data["gate_result"] == "can_continue"
    assert data["completion_percent"] == 0
    assert data["state_json"] is not None
    assert data["output_json"] is not None
    assert data["llm_provider"] == "mock"


async def test_generate_snapshot_stores_deterministic_state(client: AsyncClient):
    token = await create_user_and_token(client, "state@test.com")
    project_id = await _create_project(client, token)
    resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "State Snapshot"},
        headers=auth_header(token),
    )
    data = resp.json()
    state = json.loads(data["state_json"])
    assert state["current_stage"] == "planning_needed"
    assert state["gate_result"] == "can_continue"


async def test_generate_snapshot_empty_title_rejected(client: AsyncClient):
    token = await create_user_and_token(client, "empty@test.com")
    project_id = await _create_project(client, token)
    resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": ""},
        headers=auth_header(token),
    )
    assert resp.status_code == 422


# --- List Snapshots ---

async def test_list_snapshots(client: AsyncClient):
    token = await create_user_and_token(client, "list@test.com")
    project_id = await _create_project(client, token)
    # Generate one
    await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Snap 1"},
        headers=auth_header(token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/orchestration/snapshots",
        headers=auth_header(token),
    )
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 1
    assert items[0]["title"] == "Snap 1"


# --- Get Snapshot ---

async def test_get_snapshot(client: AsyncClient):
    token = await create_user_and_token(client, "get@test.com")
    project_id = await _create_project(client, token)
    gen_resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Detail Snap"},
        headers=auth_header(token),
    )
    snap_id = gen_resp.json()["id"]
    resp = await client.get(
        f"/api/orchestration/snapshots/{snap_id}",
        headers=auth_header(token),
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "Detail Snap"


# --- Acknowledge ---

async def test_acknowledge_snapshot(client: AsyncClient):
    token = await create_user_and_token(client, "ack@test.com")
    project_id = await _create_project(client, token)
    gen_resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Ack Snap"},
        headers=auth_header(token),
    )
    snap_id = gen_resp.json()["id"]
    resp = await client.post(
        f"/api/orchestration/snapshots/{snap_id}/acknowledge",
        headers=auth_header(token),
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "acknowledged"
    assert resp.json()["acknowledged_at"] is not None


async def test_acknowledge_already_acknowledged_fails(client: AsyncClient):
    token = await create_user_and_token(client, "ack2@test.com")
    project_id = await _create_project(client, token)
    gen_resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Ack Fail"},
        headers=auth_header(token),
    )
    snap_id = gen_resp.json()["id"]
    await client.post(
        f"/api/orchestration/snapshots/{snap_id}/acknowledge",
        headers=auth_header(token),
    )
    resp = await client.post(
        f"/api/orchestration/snapshots/{snap_id}/acknowledge",
        headers=auth_header(token),
    )
    assert resp.status_code == 400


# --- Archive ---

async def test_archive_generated_snapshot(client: AsyncClient):
    token = await create_user_and_token(client, "arc1@test.com")
    project_id = await _create_project(client, token)
    gen_resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Arc Gen"},
        headers=auth_header(token),
    )
    snap_id = gen_resp.json()["id"]
    resp = await client.post(
        f"/api/orchestration/snapshots/{snap_id}/archive",
        headers=auth_header(token),
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "archived"
    assert resp.json()["archived_at"] is not None


async def test_archive_acknowledged_snapshot(client: AsyncClient):
    token = await create_user_and_token(client, "arc2@test.com")
    project_id = await _create_project(client, token)
    gen_resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Arc Ack"},
        headers=auth_header(token),
    )
    snap_id = gen_resp.json()["id"]
    await client.post(
        f"/api/orchestration/snapshots/{snap_id}/acknowledge",
        headers=auth_header(token),
    )
    resp = await client.post(
        f"/api/orchestration/snapshots/{snap_id}/archive",
        headers=auth_header(token),
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "archived"


async def test_archive_already_archived_fails(client: AsyncClient):
    token = await create_user_and_token(client, "arc3@test.com")
    project_id = await _create_project(client, token)
    gen_resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Arc Fail"},
        headers=auth_header(token),
    )
    snap_id = gen_resp.json()["id"]
    await client.post(
        f"/api/orchestration/snapshots/{snap_id}/archive",
        headers=auth_header(token),
    )
    resp = await client.post(
        f"/api/orchestration/snapshots/{snap_id}/archive",
        headers=auth_header(token),
    )
    assert resp.status_code == 400


# --- Audit Logs ---

async def test_audit_log_created_for_generation(client: AsyncClient):
    token = await create_user_and_token(client, "audit1@test.com")
    project_id = await _create_project(client, token)
    await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Audit Snap"},
        headers=auth_header(token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/audit",
        headers=auth_header(token),
    )
    logs = resp.json()
    orch_logs = [l for l in logs if l["entity_type"] == "orchestration_snapshot"]
    assert len(orch_logs) >= 1
    created_log = [l for l in orch_logs if l["action"] == "created"]
    assert len(created_log) >= 1


async def test_audit_log_created_for_acknowledgement(client: AsyncClient):
    token = await create_user_and_token(client, "audit2@test.com")
    project_id = await _create_project(client, token)
    gen_resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Audit Ack"},
        headers=auth_header(token),
    )
    snap_id = gen_resp.json()["id"]
    await client.post(
        f"/api/orchestration/snapshots/{snap_id}/acknowledge",
        headers=auth_header(token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/audit",
        headers=auth_header(token),
    )
    logs = resp.json()
    ack_logs = [
        l for l in logs
        if l["entity_type"] == "orchestration_snapshot" and l["action"] == "acknowledged"
    ]
    assert len(ack_logs) >= 1


async def test_audit_log_created_for_archival(client: AsyncClient):
    token = await create_user_and_token(client, "audit3@test.com")
    project_id = await _create_project(client, token)
    gen_resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Audit Arc"},
        headers=auth_header(token),
    )
    snap_id = gen_resp.json()["id"]
    await client.post(
        f"/api/orchestration/snapshots/{snap_id}/archive",
        headers=auth_header(token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/audit",
        headers=auth_header(token),
    )
    logs = resp.json()
    arc_logs = [
        l for l in logs
        if l["entity_type"] == "orchestration_snapshot" and l["action"] == "archived"
    ]
    assert len(arc_logs) >= 1


async def test_audit_log_does_not_contain_full_outputs(client: AsyncClient):
    token = await create_user_and_token(client, "audit4@test.com")
    project_id = await _create_project(client, token)
    await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "No Secrets"},
        headers=auth_header(token),
    )
    resp = await client.get(
        f"/api/projects/{project_id}/audit",
        headers=auth_header(token),
    )
    logs = resp.json()
    for log in logs:
        if log["metadata_json"]:
            meta = json.loads(log["metadata_json"])
            assert "output_json" not in meta
            assert "state_json" not in meta
            assert "api_key" not in str(meta).lower()


async def test_api_response_does_not_include_api_key(client: AsyncClient):
    token = await create_user_and_token(client, "nokey@test.com")
    project_id = await _create_project(client, token)
    resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Key Check"},
        headers=auth_header(token),
    )
    data = resp.json()
    data_str = json.dumps(data)
    assert "api_key" not in data_str.lower()
    assert "change-me" not in data_str


# --- Client Cannot Set Protected Fields ---

async def test_client_cannot_set_owner_id(client: AsyncClient):
    token = await create_user_and_token(client, "own@test.com")
    project_id = await _create_project(client, token)
    resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Test", "owner_id": "hacker-id"},
        headers=auth_header(token),
    )
    # Should succeed but ignore owner_id
    assert resp.status_code == 201
    assert resp.json()["current_stage"] == "planning_needed"


async def test_client_cannot_set_state_json(client: AsyncClient):
    token = await create_user_and_token(client, "state2@test.com")
    project_id = await _create_project(client, token)
    resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Test", "state_json": '{"hacked": true}'},
        headers=auth_header(token),
    )
    assert resp.status_code == 201
    data = resp.json()
    state = json.loads(data["state_json"])
    assert "hacked" not in state


async def test_client_cannot_set_output_json(client: AsyncClient):
    token = await create_user_and_token(client, "out@test.com")
    project_id = await _create_project(client, token)
    resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Test", "output_json": '{"fake": true}'},
        headers=auth_header(token),
    )
    assert resp.status_code == 201
    data = resp.json()
    output = json.loads(data["output_json"])
    assert "fake" not in output


async def test_client_cannot_set_current_stage(client: AsyncClient):
    token = await create_user_and_token(client, "stage2@test.com")
    project_id = await _create_project(client, token)
    resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Test", "current_stage": "release_ready"},
        headers=auth_header(token),
    )
    assert resp.status_code == 201
    assert resp.json()["current_stage"] == "planning_needed"


async def test_client_cannot_set_gate_result(client: AsyncClient):
    token = await create_user_and_token(client, "gate@test.com")
    project_id = await _create_project(client, token)
    resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Test", "gate_result": "release_ready"},
        headers=auth_header(token),
    )
    assert resp.status_code == 201
    assert resp.json()["gate_result"] == "can_continue"
