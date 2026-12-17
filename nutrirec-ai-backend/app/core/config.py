"""
app/core/config.py
Konfigurasi aplikasi dibaca dari variabel lingkungan (.env).
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from sqlalchemy.engine import URL, make_url

DEFAULT_ALLOWED_ORIGINS = (
    "http://localhost:3000,http://127.0.0.1:5500,"
    "http://127.0.0.1:8001,http://localhost:8001,"
    "http://127.0.0.1:8002,http://localhost:8002"
)


def normalize_database_url(value: str) -> URL:
    """Use the installed PyMySQL driver for Railway's mysql:// URLs."""
    url = make_url(value)
    if url.drivername == "mysql":
        return url.set(drivername="mysql+pymysql")
    return url


class Settings(BaseSettings):
    """Seluruh konfigurasi aplikasi NutriRec AI.

    Nilai default hanya untuk pengembangan lokal; selalu timpa lewat .env
    pada lingkungan produksi.
    """

    # ── Koneksi database ──────────────────────────────────────────────────
    DATABASE_URL: str = (
        "mysql+pymysql://nutrirec_user:password@localhost:3306/nutrirec_db"
    )

    # ── Metadata aplikasi ─────────────────────────────────────────────────
    APP_ENV: str = "development"
    DEBUG: bool = True
    PORT: int = 8000
    DEMO_MODE: bool = False

    # Required for API access in deployment. Kept optional in local development.
    API_ACCESS_TOKEN: str | None = None

    # ── CORS ──────────────────────────────────────────────────────────────
    ALLOWED_ORIGINS: str = DEFAULT_ALLOWED_ORIGINS

    # ── Versi dataset yang aktif ──────────────────────────────────────────
    DATASET_VERSION: str = "food-v2-demo-PD11-R2"

    # Hybrid model profiles are opt-in. Keep the historical API artifact as
    # default until a candidate has passed isolated integration tests.
    HYBRID_MODEL_PROFILE: str = "legacy"
    HYBRID_MODEL_CANDIDATE_DIR: str | None = None
    HYBRID_CBF_FALLBACK: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    @property
    def allowed_origins_list(self) -> list[str]:
        """Konversi string ALLOWED_ORIGINS menjadi list."""
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


@lru_cache()
def get_settings() -> Settings:
    """Kembalikan instance Settings yang di-cache (singleton)."""
    return Settings()
