"""Tests for centralized exception handling and the error response contract."""

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.core.errors import register_exception_handlers
from main import app

EXPECTED_ERROR_KEYS = {"code", "message", "details"}


def _make_test_app() -> FastAPI:
    test_app = FastAPI()
    register_exception_handlers(test_app)

    @test_app.get("/echo")
    async def echo(id: int) -> dict[str, int]:
        return {"id": id}

    @test_app.get("/explode")
    async def explode() -> None:
        raise RuntimeError("sensitive internal detail 12345")

    @test_app.get("/conflict")
    async def conflict() -> None:
        raise HTTPException(status_code=409, detail="Resource already exists")

    return test_app


def test_invalid_route_returns_404_with_error_contract() -> None:
    client = TestClient(app)
    response = client.get("/definitely-not-a-route")
    assert response.status_code == 404
    body = response.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == EXPECTED_ERROR_KEYS
    assert body["error"]["code"] == "NOT_FOUND"
    assert isinstance(body["error"]["details"], list)
    assert "Traceback" not in response.text


def test_validation_error_uses_error_contract() -> None:
    client = TestClient(_make_test_app())
    response = client.get("/echo")
    assert response.status_code == 422
    body = response.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == EXPECTED_ERROR_KEYS
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["message"] == "Request validation failed"
    details = body["error"]["details"]
    assert isinstance(details, list) and len(details) >= 1
    assert set(details[0]) == {"loc", "msg", "type"}
    assert details[0]["loc"][-1] == "id"


def test_validation_error_does_not_leak_input_values() -> None:
    client = TestClient(_make_test_app())
    response = client.get("/echo", params={"id": "secret-value-12345"})
    assert response.status_code == 422
    assert "secret-value-12345" not in response.text


def test_unexpected_exception_returns_generic_500() -> None:
    client = TestClient(_make_test_app(), raise_server_exceptions=False)
    response = client.get("/explode")
    assert response.status_code == 500
    body = response.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == EXPECTED_ERROR_KEYS
    assert body["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "sensitive internal detail" not in response.text
    assert "12345" not in response.text
    assert "Traceback" not in response.text
    assert "RuntimeError" not in response.text


def test_http_exception_uses_error_contract() -> None:
    client = TestClient(_make_test_app())
    response = client.get("/conflict")
    assert response.status_code == 409
    body = response.json()
    assert set(body) == {"error"}
    assert body["error"]["code"] == "CONFLICT"
    assert body["error"]["message"] == "Resource already exists"
    assert body["error"]["details"] == []
