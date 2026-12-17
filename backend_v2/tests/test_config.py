"""Tests for centralized configuration loading and validation."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings, get_settings


def test_defaults_applied() -> None:
    settings = Settings(_env_file=None)
    assert settings.APP_NAME == "VYRA API"
    assert settings.APP_VERSION == "2.0.0"
    assert settings.ENVIRONMENT == "development"
    assert settings.DEBUG is False
    assert settings.API_V1_PREFIX == "/api/v1"
    assert settings.DATABASE_URL.startswith("postgresql")
    assert settings.LOG_LEVEL == "INFO"
    assert settings.CORS_ORIGINS == ["http://localhost:3000", "http://localhost:5173"]


def test_environment_variables_override_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_NAME", "Custom API")
    monkeypatch.setenv("DEBUG", "true")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    monkeypatch.setenv("API_V1_PREFIX", "/internal/v1")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://db-host:5432/custom")

    settings = Settings(_env_file=None)
    assert settings.APP_NAME == "Custom API"
    assert settings.DEBUG is True
    assert settings.LOG_LEVEL == "DEBUG"
    assert settings.API_V1_PREFIX == "/internal/v1"
    assert settings.DATABASE_URL == "postgresql+psycopg://db-host:5432/custom"


def test_cors_origins_comma_separated(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "http://a.example:3000, https://b.example")
    settings = Settings(_env_file=None)
    assert settings.CORS_ORIGINS == ["http://a.example:3000", "https://b.example"]


def test_cors_origins_json_format(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", '["https://app.example.com"]')
    settings = Settings(_env_file=None)
    assert settings.CORS_ORIGINS == ["https://app.example.com"]


def test_dotenv_file_is_supported(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text('APP_NAME="VYRA from dotenv"\nDEBUG=true\n', encoding="utf-8")
    settings = Settings()
    assert settings.APP_NAME == "VYRA from dotenv"
    assert settings.DEBUG is True


def test_invalid_environment_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "staging")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_invalid_log_level_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "verbose")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_invalid_api_prefix_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("API_V1_PREFIX", "api/v1")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_invalid_database_url_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "mysql://localhost/db")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_invalid_bool_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEBUG", "not-a-bool")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_invalid_cors_json_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "[not-valid-json")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_wildcard_cors_origin_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "*")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_production_rejects_debug(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("DEBUG", "true")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_production_environment_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.com")
    settings = Settings(_env_file=None)
    assert settings.ENVIRONMENT == "production"
    assert settings.DEBUG is False


def test_get_settings_returns_cached_instance() -> None:
    get_settings.cache_clear()
    first = get_settings()
    second = get_settings()
    assert first is second
