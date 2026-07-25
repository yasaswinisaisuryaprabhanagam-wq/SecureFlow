"""Tests for authentication endpoints."""

import pytest


# --- Signup Tests ---


@pytest.mark.asyncio
async def test_signup_success(client):
    """Valid signup creates user and returns profile."""
    response = await client.post(
        "/api/auth/signup",
        json={
            "email": "alice@example.com",
            "password": "securepass123",
            "full_name": "Alice Smith",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "alice@example.com"
    assert data["full_name"] == "Alice Smith"
    assert data["role"] == "member"
    assert data["is_active"] is True
    assert "id" in data
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_signup_duplicate_email(client):
    """Signup with existing email returns 409."""
    payload = {
        "email": "bob@example.com",
        "password": "securepass123",
        "full_name": "Bob Jones",
    }
    await client.post("/api/auth/signup", json=payload)
    response = await client.post("/api/auth/signup", json=payload)
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


@pytest.mark.asyncio
async def test_signup_email_normalized_lowercase(client):
    """Email is normalized to lowercase."""
    response = await client.post(
        "/api/auth/signup",
        json={
            "email": "Alice@EXAMPLE.com",
            "password": "securepass123",
            "full_name": "Alice",
        },
    )
    assert response.status_code == 201
    assert response.json()["email"] == "alice@example.com"


@pytest.mark.asyncio
async def test_signup_short_password_rejected(client):
    """Password shorter than 8 chars is rejected."""
    response = await client.post(
        "/api/auth/signup",
        json={"email": "user@example.com", "password": "short", "full_name": "User"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_signup_invalid_email_rejected(client):
    """Invalid email format is rejected."""
    response = await client.post(
        "/api/auth/signup",
        json={"email": "not-an-email", "password": "securepass123", "full_name": "User"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_signup_missing_fields_rejected(client):
    """Missing required fields returns 422."""
    response = await client.post("/api/auth/signup", json={})
    assert response.status_code == 422


# --- Login Tests ---


@pytest.mark.asyncio
async def test_login_success(client):
    """Valid credentials return access token."""
    await client.post(
        "/api/auth/signup",
        json={
            "email": "alice@example.com",
            "password": "securepass123",
            "full_name": "Alice",
        },
    )
    response = await client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "securepass123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    """Wrong password returns 401."""
    await client.post(
        "/api/auth/signup",
        json={
            "email": "alice@example.com",
            "password": "securepass123",
            "full_name": "Alice",
        },
    )
    response = await client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401
    assert "Invalid email or password" in response.json()["detail"]


@pytest.mark.asyncio
async def test_login_nonexistent_user(client):
    """Login for nonexistent user returns 401."""
    response = await client.post(
        "/api/auth/login",
        json={"email": "noone@example.com", "password": "securepass123"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_case_insensitive_email(client):
    """Login works regardless of email casing."""
    await client.post(
        "/api/auth/signup",
        json={
            "email": "alice@example.com",
            "password": "securepass123",
            "full_name": "Alice",
        },
    )
    response = await client.post(
        "/api/auth/login",
        json={"email": "Alice@Example.COM", "password": "securepass123"},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


# --- Protected Endpoint Tests ---


@pytest.mark.asyncio
async def test_me_with_valid_token(client):
    """GET /me with valid token returns user profile."""
    await client.post(
        "/api/auth/signup",
        json={
            "email": "alice@example.com",
            "password": "securepass123",
            "full_name": "Alice Smith",
        },
    )
    login_resp = await client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "securepass123"},
    )
    token = login_resp.json()["access_token"]

    response = await client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "alice@example.com"
    assert data["full_name"] == "Alice Smith"


@pytest.mark.asyncio
async def test_me_without_token(client):
    """GET /me without token returns 403."""
    response = await client.get("/api/auth/me")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_me_with_invalid_token(client):
    """GET /me with invalid token returns 401."""
    response = await client.get(
        "/api/auth/me", headers={"Authorization": "Bearer invalid.token.here"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_with_expired_token(client):
    """GET /me with expired token returns 401."""
    from datetime import datetime, timedelta, timezone

    from jose import jwt

    from app.config import settings

    # Create a token that expired 1 hour ago
    expired_payload = {
        "sub": "some-user-id",
        "exp": datetime.now(timezone.utc) - timedelta(hours=1),
    }
    expired_token = jwt.encode(
        expired_payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
    )

    response = await client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert response.status_code == 401
