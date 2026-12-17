"""Tests for the application health endpoints."""

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from main import app

EXPECTED_KEYS = {"status", "application", "version", "environment"}


def test_root_health_returns_200() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200


def test_versioned_health_returns_200() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/health")
    assert response.status_code == 200


def test_root_health_payload() -> None:
    body = TestClient(app).get("/health").json()
    assert body == {
        "status": "ok",
        "application": "VYRA API",
        "version": "2.0.0",
        "environment": "development",
    }


def test_versioned_health_payload() -> None:
    body = TestClient(app).get("/api/v1/health").json()
    assert set(body) == EXPECTED_KEYS
    assert body["status"] == "ok"
    assert body["application"] == "VYRA API"
    assert body["version"] == "2.0.0"
    assert body["environment"] == "development"


def test_health_responses_are_consistent() -> None:
    client = TestClient(app)
    root_body = client.get("/health").json()
    versioned_body = client.get("/api/v1/health").json()
    assert root_body == versioned_body
    assert set(root_body) == EXPECTED_KEYS


def test_health_reflects_configured_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "testing")
    get_settings.cache_clear()
    body = TestClient(app).get("/health").json()
    assert body["environment"] == "testing"


@pytest.mark.asyncio
async def test_health_endpoint_async() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
