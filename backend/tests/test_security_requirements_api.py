"""Tests for security requirements API endpoints."""

import pytest

from tests.conftest import auth_header, create_user_and_token


async def _setup(client, token):
    pr = await client.post("/api/projects", json={"name": "P"}, headers=auth_header(token))
    pid = pr.json()["id"]
    wi = await client.post(
        f"/api/projects/{pid}/work-items",
        json={"item_type": "story", "title": "S1"},
        headers=auth_header(token),
    )
    return pid, wi.json()["id"]


@pytest.mark.asyncio
async def test_create_security_requirement(client):
    token = await create_user_and_token(client)
    _, wid = await _setup(client, token)
    resp = await client.post(
        f"/api/work-items/{wid}/security-requirements",
        json={
            "category": "authorization",
            "requirement": "Only owner can delete project.",
            "status": "approved",
        },
        headers=auth_header(token),
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["category"] == "authorization"
    assert data["requirement"] == "Only owner can delete project."
    assert data["status"] == "approved"


@pytest.mark.asyncio
async def test_list_security_requirements(client):
    token = await create_user_and_token(client)
    _, wid = await _setup(client, token)
    await client.post(
        f"/api/work-items/{wid}/security-requirements",
        json={"category": "authentication", "requirement": "JWT required"},
        headers=auth_header(token),
    )
    await client.post(
        f"/api/work-items/{wid}/security-requirements",
        json={"category": "input_validation", "requirement": "Validate all inputs"},
        headers=auth_header(token),
    )
    resp = await client.get(
        f"/api/work-items/{wid}/security-requirements", headers=auth_header(token)
    )
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_update_security_requirement(client):
    token = await create_user_and_token(client)
    _, wid = await _setup(client, token)
    cr = await client.post(
        f"/api/work-items/{wid}/security-requirements",
        json={"category": "authorization", "requirement": "Old req"},
        headers=auth_header(token),
    )
    sid = cr.json()["id"]
    resp = await client.patch(
        f"/api/security-requirements/{sid}",
        json={"requirement": "Updated req", "status": "implemented"},
        headers=auth_header(token),
    )
    assert resp.status_code == 200
    assert resp.json()["requirement"] == "Updated req"
    assert resp.json()["status"] == "implemented"


@pytest.mark.asyncio
async def test_delete_security_requirement(client):
    token = await create_user_and_token(client)
    _, wid = await _setup(client, token)
    cr = await client.post(
        f"/api/work-items/{wid}/security-requirements",
        json={"category": "secrets", "requirement": "No hardcoded secrets"},
        headers=auth_header(token),
    )
    sid = cr.json()["id"]
    resp = await client.delete(
        f"/api/security-requirements/{sid}", headers=auth_header(token)
    )
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_cannot_access_other_user_security_reqs(client):
    token_a = await create_user_and_token(client, "a@test.com")
    token_b = await create_user_and_token(client, "b@test.com")
    _, wid = await _setup(client, token_a)
    cr = await client.post(
        f"/api/work-items/{wid}/security-requirements",
        json={"category": "authorization", "requirement": "Secret"},
        headers=auth_header(token_a),
    )
    sid = cr.json()["id"]
    resp = await client.patch(
        f"/api/security-requirements/{sid}",
        json={"requirement": "Hacked"},
        headers=auth_header(token_b),
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_invalid_category_rejected(client):
    token = await create_user_and_token(client)
    _, wid = await _setup(client, token)
    resp = await client.post(
        f"/api/work-items/{wid}/security-requirements",
        json={"category": "invalid_cat", "requirement": "Bad"},
        headers=auth_header(token),
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_empty_requirement_rejected(client):
    token = await create_user_and_token(client)
    _, wid = await _setup(client, token)
    resp = await client.post(
        f"/api/work-items/{wid}/security-requirements",
        json={"category": "authorization", "requirement": ""},
        headers=auth_header(token),
    )
    assert resp.status_code == 422
