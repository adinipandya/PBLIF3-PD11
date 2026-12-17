"""Lightweight shared-token gate for prototype API access."""

import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader

from app.core.config import get_settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_access(api_key: str | None = Depends(api_key_header)) -> None:
    """Allow local development; require a token in deployments and fail closed otherwise."""
    settings = get_settings()
    environment = settings.APP_ENV.strip().lower()
    if environment == "development":
        return
    if environment not in {"production", "demo"}:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Lingkungan aplikasi tidak valid untuk akses API.",
        )

    expected = settings.API_ACCESS_TOKEN
    if not expected or len(expected) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Akses API belum dikonfigurasi untuk lingkungan deployment.",
        )
    if not api_key or not secrets.compare_digest(api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key tidak valid atau tidak tersedia.",
            headers={"WWW-Authenticate": "ApiKey"},
        )
