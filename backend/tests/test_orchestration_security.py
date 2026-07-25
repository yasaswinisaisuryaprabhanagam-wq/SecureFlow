"""Security tests for orchestration endpoints — cross-user isolation."""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_header, create_user_and_token

pytestmark = pytest.mark.asyncio


async def _setup_two_users(client: AsyncClient):
    token1 = await create_user_and_token(client, "sec1@test.com")
    token2 = await create_user_and_token(client, "sec2@test.com")
    resp = await client.post(
        "/api/projects",
        json={"name": "Secure Project"},
        headers=auth_header(token1),
    )
    project_id = resp.json()["id"]
    gen_resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Secure Snap"},
        headers=auth_header(token1),
    )
    snap_id = gen_resp.json()["id"]
    return token1, token2, project_id, snap_id


async def test_cross_user_view_snapshot_blocked(client: AsyncClient):
    _, token2, _, snap_id = await _setup_two_users(client)
    resp = await client.get(
        f"/api/orchestration/snapshots/{snap_id}",
        headers=auth_header(token2),
    )
    assert resp.status_code == 404


async def test_cross_user_list_snapshots_empty(client: AsyncClient):
    _, token2, project_id, _ = await _setup_two_users(client)
    resp = await client.get(
        f"/api/projects/{project_id}/orchestration/snapshots",
        headers=auth_header(token2),
    )
    assert resp.status_code == 200
    assert resp.json() == []


async def test_cross_user_acknowledge_blocked(client: AsyncClient):
    _, token2, _, snap_id = await _setup_two_users(client)
    resp = await client.post(
        f"/api/orchestration/snapshots/{snap_id}/acknowledge",
        headers=auth_header(token2),
    )
    assert resp.status_code == 404


async def test_cross_user_archive_blocked(client: AsyncClient):
    _, token2, _, snap_id = await _setup_two_users(client)
    resp = await client.post(
        f"/api/orchestration/snapshots/{snap_id}/archive",
        headers=auth_header(token2),
    )
    assert resp.status_code == 404


async def test_cross_user_generate_blocked(client: AsyncClient):
    _, token2, project_id, _ = await _setup_two_users(client)
    resp = await client.post(
        f"/api/projects/{project_id}/orchestration/snapshots/generate",
        json={"title": "Hacker Snap"},
        headers=auth_header(token2),
    )
    assert resp.status_code == 404


async def test_cross_user_state_blocked(client: AsyncClient):
    _, token2, project_id, _ = await _setup_two_users(client)
    resp = await client.get(
        f"/api/projects/{project_id}/orchestration/state",
        headers=auth_header(token2),
    )
    assert resp.status_code == 404
