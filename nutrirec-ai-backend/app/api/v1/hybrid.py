"""Local exploratory hybrid recommendation endpoint."""

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.config import get_settings
from app.schemas.hybrid import HasilHybridResponse
from app.schemas.personalisasi import PermintaanPersonalisasi
from app.services.hybrid_service import (
    ALPHA,
    EXPERIMENTAL_WARNING,
    HybridModelUnavailableError,
    HybridScoringError,
    rekomendasi_hybrid,
)

router = APIRouter(prefix="/recommendations", tags=["Rekomendasi Hybrid Eksploratif"])
logger = logging.getLogger(__name__)


@router.post(
    "/hybrid",
    response_model=HasilHybridResponse,
    summary="Rekomendasi hybrid lokal (eksploratif)",
    description="Menggabungkan skor content-based dan prediksi rating ML tersimpan. Bukan model produksi.",
)
def rekomendasi_hybrid_endpoint(
    permintaan: PermintaanPersonalisasi,
    db: Session = Depends(get_db),
) -> HasilHybridResponse:
    try:
        result = rekomendasi_hybrid(db, permintaan)
    except NotImplementedError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Hybrid recommendation database operation failed.")
        raise HTTPException(status_code=503, detail="Layanan rekomendasi sementara tidak tersedia.") from exc
    except HybridModelUnavailableError as exc:
        logger.exception("Saved exploratory model could not be loaded or used.")
        raise HTTPException(status_code=503, detail="Artefak model hybrid lokal tidak siap digunakan.") from exc
    except HybridScoringError as exc:
        logger.exception("Hybrid recommendation scores violated the response contract.")
        raise HTTPException(status_code=500, detail="Perhitungan skor rekomendasi gagal.") from exc
    warning = EXPERIMENTAL_WARNING
    settings = get_settings()
    if settings.APP_ENV.lower() == "demo" and settings.DEMO_MODE:
        warning += (
            " MODE DEMO: menu dengan alergen tercatat yang belum diverifikasi "
            "dapat tampil; filter hanya mencocokkan daftar tercatat dan hasil "
            "bukan pernyataan bebas alergen atau aman dikonsumsi."
        )
    return HasilHybridResponse(**result, alpha=ALPHA, peringatan=warning)
