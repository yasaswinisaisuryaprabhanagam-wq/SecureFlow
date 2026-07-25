"""Tests for the health check endpoint."""

import pytest


@pytest.mark.asyncio
async def test_health_returns_ok(client):
    """Health endpoint returns status ok with service info."""
    response = await client.get("/health")

    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "secureflow-backend"
    assert data["version"] == "0.1.0"


@pytest.mark.asyncio
async def test_health_response_has_required_fields(client):
    """Health endpoint response contains all expected fields."""
    response = await client.get("/health")
    data = response.json()

    required_fields = {"status", "service", "version"}
    assert required_fields.issubset(data.keys())
