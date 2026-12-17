"""Initialize a fresh deployment database safely, then start the API."""

from __future__ import annotations

import os
import subprocess
import sys
import logging
from pathlib import Path
from sqlalchemy.engine import make_url

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(PROJECT_ROOT)
logger = logging.getLogger("nutrirec.deployment")

from app.core.config import get_settings  # noqa: E402


def main() -> None:
    settings = get_settings()
    app_env = settings.APP_ENV.lower()
    if app_env not in {"production", "demo"}:
        raise RuntimeError("Deployment entrypoint hanya untuk APP_ENV=production atau demo.")
    if settings.DEBUG:
        raise RuntimeError("DEBUG harus false untuk deployment.")
    if app_env == "demo" and not settings.DEMO_MODE:
        raise RuntimeError("APP_ENV=demo wajib dipasangkan dengan DEMO_MODE=true.")
    if app_env == "production" and settings.DEMO_MODE:
        raise RuntimeError("DEMO_MODE tidak diizinkan pada APP_ENV=production.")
    database_url = make_url(settings.DATABASE_URL)
    database_name = Path(database_url.database or "").name.lower()
    if app_env == "demo" and "demo" not in database_name:
        raise RuntimeError(
            "Mode demo memerlukan database terpisah dengan nama yang memuat 'demo'."
        )
    if app_env == "production" and "demo" in database_name:
        raise RuntimeError("Database demo tidak boleh dipakai oleh APP_ENV=production.")
    if not settings.API_ACCESS_TOKEN or len(settings.API_ACCESS_TOKEN) < 32:
        raise RuntimeError("API_ACCESS_TOKEN wajib diisi minimal 32 karakter.")
    if not settings.ALLOWED_ORIGINS.strip():
        raise RuntimeError("ALLOWED_ORIGINS wajib berisi origin frontend yang disetujui.")

    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True)

    from sqlalchemy import func, select  # noqa: E402
    from app.db.session import SessionLocal  # noqa: E402
    from app.models.makanan import Makanan  # noqa: E402

    with SessionLocal() as db:
        food_count = db.scalar(select(func.count()).select_from(Makanan))

    # Only seed a genuinely empty deployment DB; never overwrite a populated catalog.
    if food_count == 0:
        catalog_path = PROJECT_ROOT.parent / "data" / "Dataset_makanan.xlsx"
        if not catalog_path.is_file():
            raise RuntimeError(
                "Database deployment kosong dan katalog tidak tersedia di image. "
                "Seed katalog hanya setelah izin distribusi diverifikasi."
            )
        subprocess.run(
            [
                sys.executable,
                "scripts/import_dataset.py",
                "--file",
                str(catalog_path),
            ],
            check=True,
        )

    from app.db.session import check_db_connection  # noqa: E402
    from app.services.hybrid_service import (  # noqa: E402
        HybridModelUnavailableError,
        _active_model_profile,
    )

    if not check_db_connection():
        raise RuntimeError("Database deployment belum siap setelah migrasi.")
    # Validate the explicitly selected runtime profile. This loads a saved
    # pipeline only; it never trains during startup or a request.
    try:
        _active_model_profile()
    except HybridModelUnavailableError:
        if not settings.HYBRID_CBF_FALLBACK:
            raise
        # Keep integrity checks fail-closed: an invalid/missing model is never
        # loaded. Continue only when the operator explicitly chose CBF fallback;
        # the request path applies the same deterministic allergy/catalog filter.
        logger.exception(
            "Configured model is unavailable; startup continues because "
            "HYBRID_CBF_FALLBACK=true. Recommendation requests will be CBF-only."
        )

    import uvicorn  # noqa: E402

    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.PORT)


if __name__ == "__main__":
    main()
