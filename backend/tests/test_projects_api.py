"""Tests for project API endpoints."""

import pytest

from tests.conftest import auth_header, create_user_and_token


@pytest.mark.asyncio
async def test_create_project(client):
    token = await create_user_and_token(client)
    resp = await client.post(
        "/api/projects",
        json={"name": "My Project", "description": "Test project"},
        headers=auth_header(token),
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "My Project"
    assert data["status"] == "active"
    assert "id" in data


@pytest.mark.asyncio
async def test_list_own_projects(client):
    token = await create_user_and_token(client)
    await client.post("/api/projects", json={"name": "P1"}, headers=auth_header(token))
    await client.post("/api/projects", json={"name": "P2"}, headers=auth_header(token))
    resp = await client.get("/api/projects", headers=auth_header(token))
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_get_own_project(client):
    token = await create_user_and_token(client)
    create_resp = await client.post(
        "/api/projects", json={"name": "P1"}, headers=auth_header(token)
    )
    pid = create_resp.json()["id"]
    resp = await client.get(f"/api/projects/{pid}", headers=auth_header(token))
    assert resp.status_code == 200
    assert resp.json()["name"] == "P1"


@pytest.mark.asyncio
async def test_update_own_project(client):
    token = await create_user_and_token(client)
    create_resp = await client.post(
        "/api/projects", json={"name": "Old"}, headers=auth_header(token)
    )
    pid = create_resp.json()["id"]
    resp = await client.patch(
        f"/api/projects/{pid}",
        json={"name": "New", "status": "archived"},
        headers=auth_header(token),
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "New"
    assert resp.json()["status"] == "archived"


@pytest.mark.asyncio
async def test_delete_own_project(client):
    token = await create_user_and_token(client)
    create_resp = await client.post(
        "/api/projects", json={"name": "ToDelete"}, headers=auth_header(token)
    )
    pid = create_resp.json()["id"]
    resp = await client.delete(f"/api/projects/{pid}", headers=auth_header(token))
    assert resp.status_code == 204
    resp = await client.get(f"/api/projects/{pid}", headers=auth_header(token))
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_cannot_view_other_user_project(client):
    token_a = await create_user_and_token(client, "a@test.com")
    token_b = await create_user_and_token(client, "b@test.com")
    create_resp = await client.post(
        "/api/projects", json={"name": "A's project"}, headers=auth_header(token_a)
    )
    pid = create_resp.json()["id"]
    resp = await client.get(f"/api/projects/{pid}", headers=auth_header(token_b))
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_cannot_update_other_user_project(client):
    token_a = await create_user_and_token(client, "a@test.com")
    token_b = await create_user_and_token(client, "b@test.com")
    create_resp = await client.post(
        "/api/projects", json={"name": "A's project"}, headers=auth_header(token_a)
    )
    pid = create_resp.json()["id"]
    resp = await client.patch(
        f"/api/projects/{pid}", json={"name": "Hacked"}, headers=auth_header(token_b)
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_cannot_delete_other_user_project(client):
    token_a = await create_user_and_token(client, "a@test.com")
    token_b = await create_user_and_token(client, "b@test.com")
    create_resp = await client.post(
        "/api/projects", json={"name": "A's project"}, headers=auth_header(token_a)
    )
    pid = create_resp.json()["id"]
    resp = await client.delete(f"/api/projects/{pid}", headers=auth_header(token_b))
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_unauthenticated_cannot_access_projects(client):
    resp = await client.get("/api/projects")
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_invalid_project_input(client):
    token = await create_user_and_token(client)
    resp = await client.post(
        "/api/projects", json={"name": ""}, headers=auth_header(token)
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_list_excludes_other_user_projects(client):
    token_a = await create_user_and_token(client, "a@test.com")
    token_b = await create_user_and_token(client, "b@test.com")
    await client.post("/api/projects", json={"name": "A's"}, headers=auth_header(token_a))
    await client.post("/api/projects", json={"name": "B's"}, headers=auth_header(token_b))
    resp = await client.get("/api/projects", headers=auth_header(token_a))
    projects = resp.json()
    assert len(projects) == 1
    assert projects[0]["name"] == "A's"
