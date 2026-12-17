"""Tests for application initialization, metadata, lifespan, docs and CORS."""

import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import main
from main import app


def test_application_imports_successfully() -> None:
    assert main is not None
    assert app is not None


def test_application_is_fastapi_instance() -> None:
    assert isinstance(app, FastAPI)


def test_application_metadata() -> None:
    assert app.title == "VYRA API"
    assert app.version == "2.0.0"
    assert app.description
    assert app.docs_url == "/docs"
    assert app.redoc_url == "/redoc"
    assert app.openapi_url == "/openapi.json"


def test_lifespan_startup_and_shutdown(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO):
        with TestClient(app) as client:
            response = client.get("/health")
            assert response.status_code == 200
    messages = [record.getMessage() for record in caplog.records]
    assert any("Application startup complete" in message for message in messages)
    assert any("Application shutdown complete" in message for message in messages)


def test_swagger_docs_available() -> None:
    client = TestClient(app)
    response = client.get("/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_redoc_available() -> None:
    client = TestClient(app)
    response = client.get("/redoc")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_openapi_schema_available() -> None:
    client = TestClient(app)
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "VYRA API"
    assert schema["info"]["version"] == "2.0.0"
    assert "/health" in schema["paths"]
    assert "/api/v1/health" in schema["paths"]


def test_cors_allows_configured_origin() -> None:
    client = TestClient(app)
    response = client.options(
        "/api/v1/health",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert "GET" in response.headers.get("access-control-allow-methods", "")
    assert response.headers.get("access-control-allow-credentials") == "true"


def test_cors_blocks_unlisted_origin() -> None:
    client = TestClient(app)
    response = client.options(
        "/api/v1/health",
        headers={"Origin": "http://unlisted.example", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in response.headers
