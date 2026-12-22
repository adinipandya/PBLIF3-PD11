"""Response contract for the local exploratory hybrid recommendation endpoint."""

from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class KandidatHybridResponse(BaseModel):
    id_makanan: int
    nama_makanan: str
    deskripsi_porsi: str
    berat_porsi_gram: Optional[Decimal] = None
    kalori: Decimal
    protein: Decimal
    karbohidrat: Decimal
    lemak: Decimal
    skor_content_based: float = Field(..., ge=0, le=100)
    # None only when the explicit CBF fallback is in use.
    skor_ml: Optional[float] = Field(..., ge=0, le=100)
    skor_hybrid: float = Field(..., ge=0, le=100)


class HasilHybridResponse(BaseModel):
    mode: str = "hybrid_eksploratif"
    versi_model: str
    versi_dataset: str
    metode_digunakan: str = "hybrid"
    fallback_digunakan: bool = False
    alpha: float = Field(..., ge=0, le=1)
    jumlah_kandidat: int
    kandidat: list[KandidatHybridResponse] = Field(default_factory=list)
    pesan_kosong: Optional[str] = None
    peringatan: str
