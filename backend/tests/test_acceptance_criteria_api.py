"""Tests for acceptance criteria API endpoints."""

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
async def test_create_acceptance_criterion(client):
    token = await create_user_and_token(client)
    _, wid = await _setup(client, token)
    resp = await client.post(
        f"/api/work-items/{wid}/acceptance-criteria",
        json={"text": "Given login, when submit, then dashboard shown."},
        headers=auth_header(token),
    )
    assert resp.status_code == 201
    assert resp.json()["text"] == "Given login, when submit, then dashboard shown."
    assert resp.json()["is_completed"] is False


@pytest.mark.asyncio
async def test_list_acceptance_criteria(client):
    token = await create_user_and_token(client)
    _, wid = await _setup(client, token)
    await client.post(
        f"/api/work-items/{wid}/acceptance-criteria",
        json={"text": "AC1"},
        headers=auth_header(token),
    )
    await client.post(
        f"/api/work-items/{wid}/acceptance-criteria",
        json={"text": "AC2"},
        headers=auth_header(token),
    )
    resp = await client.get(
        f"/api/work-items/{wid}/acceptance-criteria", headers=auth_header(token)
    )
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_update_acceptance_criterion(client):
    token = await create_user_and_token(client)
    _, wid = await _setup(client, token)
    cr = await client.post(
        f"/api/work-items/{wid}/acceptance-criteria",
        json={"text": "Old"},
        headers=auth_header(token),
    )
    cid = cr.json()["id"]
    resp = await client.patch(
        f"/api/acceptance-criteria/{cid}",
        json={"text": "New", "is_completed": True},
        headers=auth_header(token),
    )
    assert resp.status_code == 200
    assert resp.json()["text"] == "New"
    assert resp.json()["is_completed"] is True


@pytest.mark.asyncio
async def test_delete_acceptance_criterion(client):
    token = await create_user_and_token(client)
    _, wid = await _setup(client, token)
    cr = await client.post(
        f"/api/work-items/{wid}/acceptance-criteria",
        json={"text": "Delete me"},
        headers=auth_header(token),
    )
    cid = cr.json()["id"]
    resp = await client.delete(f"/api/acceptance-criteria/{cid}", headers=auth_header(token))
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_cannot_access_other_user_criteria(client):
    token_a = await create_user_and_token(client, "a@test.com")
    token_b = await create_user_and_token(client, "b@test.com")
    _, wid = await _setup(client, token_a)
    cr = await client.post(
        f"/api/work-items/{wid}/acceptance-criteria",
        json={"text": "Secret AC"},
        headers=auth_header(token_a),
    )
    cid = cr.json()["id"]
    resp = await client.patch(
        f"/api/acceptance-criteria/{cid}", json={"text": "Hacked"}, headers=auth_header(token_b)
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_empty_criterion_text_rejected(client):
    token = await create_user_and_token(client)
    _, wid = await _setup(client, token)
    resp = await client.post(
        f"/api/work-items/{wid}/acceptance-criteria",
        json={"text": ""},
        headers=auth_header(token),
    )
    assert resp.status_code == 422
