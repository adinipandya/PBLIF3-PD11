from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.core import security
from app.core.config import DEFAULT_ALLOWED_ORIGINS
from app.main import settings as app_settings


def test_api_access_is_open_in_local_development(monkeypatch):
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: SimpleNamespace(APP_ENV="development", API_ACCESS_TOKEN=None),
    )
    assert security.require_api_access(None) is None


@pytest.mark.parametrize("environment", ["", "staging", "prod"])
def test_unknown_environment_fails_closed(monkeypatch, environment):
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: SimpleNamespace(APP_ENV=environment, API_ACCESS_TOKEN=None),
    )
    with pytest.raises(HTTPException) as error:
        security.require_api_access(None)
    assert error.value.status_code == 503


def test_production_fails_closed_without_configured_token(monkeypatch):
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: SimpleNamespace(APP_ENV="production", API_ACCESS_TOKEN="short"),
    )
    with pytest.raises(HTTPException) as error:
        security.require_api_access("short")
    assert error.value.status_code == 503


def test_production_requires_matching_token(monkeypatch):
    token = "x" * 40
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: SimpleNamespace(APP_ENV="production", API_ACCESS_TOKEN=token),
    )
    with pytest.raises(HTTPException) as error:
        security.require_api_access("wrong")
    assert error.value.status_code == 401
    assert security.require_api_access(token) is None


def test_openapi_documents_api_key_for_v1(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    spec = response.json()
    assert "APIKeyHeader" in spec["components"]["securitySchemes"]
    assert spec["paths"]["/api/v1/foods"]["get"]["security"]


def test_cors_preflight_accepts_configured_frontend_origin(client):
    origin = app_settings.allowed_origins_list[0]
    response = client.options(
        "/api/v1/recommendations/hybrid",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-api-key",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert "X-API-Key" in response.headers["access-control-allow-headers"]


def test_cors_defaults_include_laravel_preview_origins():
    defaults = [origin.strip() for origin in DEFAULT_ALLOWED_ORIGINS.split(",")]
    assert "http://localhost:8002" in defaults
    assert "http://127.0.0.1:8002" in defaults
