"""Tests for work item API endpoints."""

import pytest

from tests.conftest import auth_header, create_user_and_token


async def _create_project(client, token, name="Test Project"):
    resp = await client.post("/api/projects", json={"name": name}, headers=auth_header(token))
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_create_work_item(client):
    token = await create_user_and_token(client)
    pid = await _create_project(client, token)
    resp = await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "story", "title": "User login"},
        headers=auth_header(token),
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "User login"
    assert data["item_type"] == "story"
    assert data["status"] == "planned"
    assert data["priority"] == "medium"


@pytest.mark.asyncio
async def test_list_work_items(client):
    token = await create_user_and_token(client)
    pid = await _create_project(client, token)
    await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "epic", "title": "Auth"},
        headers=auth_header(token),
    )
    await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "task", "title": "Write tests"},
        headers=auth_header(token),
    )
    resp = await client.get(f"/api/projects/{pid}/work-items", headers=auth_header(token))
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_get_work_item(client):
    token = await create_user_and_token(client)
    pid = await _create_project(client, token)
    create_resp = await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "story", "title": "Test"},
        headers=auth_header(token),
    )
    wid = create_resp.json()["id"]
    resp = await client.get(f"/api/work-items/{wid}", headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.json()["title"] == "Test"


@pytest.mark.asyncio
async def test_update_work_item(client):
    token = await create_user_and_token(client)
    pid = await _create_project(client, token)
    create_resp = await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "story", "title": "Old"},
        headers=auth_header(token),
    )
    wid = create_resp.json()["id"]
    resp = await client.patch(
        f"/api/work-items/{wid}",
        json={"title": "New", "status": "in_development", "priority": "high"},
        headers=auth_header(token),
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "New"
    assert resp.json()["status"] == "in_development"
    assert resp.json()["priority"] == "high"


@pytest.mark.asyncio
async def test_delete_work_item(client):
    token = await create_user_and_token(client)
    pid = await _create_project(client, token)
    create_resp = await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "task", "title": "Delete me"},
        headers=auth_header(token),
    )
    wid = create_resp.json()["id"]
    resp = await client.delete(f"/api/work-items/{wid}", headers=auth_header(token))
    assert resp.status_code == 204
    resp = await client.get(f"/api/work-items/{wid}", headers=auth_header(token))
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_cannot_create_work_item_in_other_user_project(client):
    token_a = await create_user_and_token(client, "a@test.com")
    token_b = await create_user_and_token(client, "b@test.com")
    pid = await _create_project(client, token_a)
    resp = await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "story", "title": "Hack"},
        headers=auth_header(token_b),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_cannot_view_other_user_work_item(client):
    token_a = await create_user_and_token(client, "a@test.com")
    token_b = await create_user_and_token(client, "b@test.com")
    pid = await _create_project(client, token_a)
    create_resp = await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "story", "title": "Secret"},
        headers=auth_header(token_a),
    )
    wid = create_resp.json()["id"]
    resp = await client.get(f"/api/work-items/{wid}", headers=auth_header(token_b))
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_invalid_item_type_rejected(client):
    token = await create_user_and_token(client)
    pid = await _create_project(client, token)
    resp = await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "invalid", "title": "Bad"},
        headers=auth_header(token),
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_invalid_parent_id_rejected(client):
    token = await create_user_and_token(client)
    pid = await _create_project(client, token)
    resp = await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "task", "title": "Bad", "parent_id": "nonexistent-id"},
        headers=auth_header(token),
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_parent_id_from_other_project_rejected(client):
    token = await create_user_and_token(client)
    pid1 = await _create_project(client, token, "P1")
    pid2 = await _create_project(client, token, "P2")
    parent_resp = await client.post(
        f"/api/projects/{pid1}/work-items",
        json={"item_type": "epic", "title": "Parent in P1"},
        headers=auth_header(token),
    )
    parent_id = parent_resp.json()["id"]
    resp = await client.post(
        f"/api/projects/{pid2}/work-items",
        json={"item_type": "story", "title": "Child in P2", "parent_id": parent_id},
        headers=auth_header(token),
    )
    assert resp.status_code == 400
