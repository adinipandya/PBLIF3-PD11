import csv
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select

from app.models import Alergen, KandunganAlergen, Makanan
from app.models.base import Base
from scripts.import_allergen_reviews import HEADERS, sync, validate_row


@pytest.mark.parametrize('status', ['Diperiksa pengelola', 'Perlu pemeriksaan lanjutan'])
def test_bulk_import_owner_review_and_idempotency(tmp_path, status):
    engine = create_engine(f"sqlite:///{tmp_path / 'review.db'}")
    Base.metadata.create_all(engine)
    from sqlalchemy.orm import Session
    with Session(engine) as db:
        db.add(Alergen(id_alergen=1, nama_alergen="Telur", kata_kunci="telur"))
        food = Makanan(id_makanan=1, nama_makanan="Menu", deskripsi_porsi="porsi", sumber_data="sumber", versi_dataset="v1")
        food.kandungan_alergen = [KandunganAlergen(id_alergen=1, status_verifikasi="Belum diverifikasi")]
        db.add(food)
        db.commit()
    path = tmp_path / "reviews.csv"
    row = dict.fromkeys(HEADERS, "")
    row.update(food_id="1", food_name="Menu", allergen_id="1", allergen_name="Telur",
               status=status, review_scope="pengelola", reviewer_id="owner-7",
               reviewer_role="Pengelola dataset", reviewed_at="2025-01-02T12:00:00",
               dataset_version="v1", source_id="recipe-1", source_url="https://example.test/recipe",
               source_accessed_at="2025-01-02", ingredient_evidence="Daftar bahan menu versi v1",
               cause_ingredient="telur", categories_reviewed="1", categories_absent="",
               conflict_resolved="true", cross_contact_reviewed="true",
               cross_contact_status="Belum diketahui", notes="Pemeriksaan katalog pengelola")
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=HEADERS)
        writer.writeheader()
        writer.writerow(row)
    url = f"sqlite:///{tmp_path / 'review.db'}"
    assert sync(path, apply=False, database_url=url) == {"rows": 1, "planned": 1, "unchanged": 0, "applied": False}
    assert sync(path, apply=True, database_url=url)["planned"] == 1
    assert sync(path, apply=True, database_url=url)["unchanged"] == 1
    with Session(engine) as db:
        relation = db.scalar(select(KandunganAlergen))
        assert relation.status_verifikasi == status
        assert relation.id_pengelola == "owner-7"
        assert relation.sumber_bukti == "https://example.test/recipe"
        if status == 'Diperiksa pengelola':
            assert relation.waktu_verifikasi.isoformat() == "2025-01-02T12:00:00"
        else:
            assert relation.waktu_verifikasi is None
    engine.dispose()


def test_owner_cannot_claim_expert_verification():
    food = Makanan(id_makanan=1, nama_makanan="Menu", deskripsi_porsi="porsi", sumber_data="sumber", versi_dataset="v1")
    allergen = Alergen(id_alergen=1, nama_alergen="Telur", kata_kunci="telur")
    row = dict.fromkeys(HEADERS, "")
    row.update(food_id="1", food_name="Menu", allergen_id="1", allergen_name="Telur",
               status="Terverifikasi", review_scope="pengelola", reviewer_id="owner-7",
               reviewer_role="Pengelola dataset", reviewed_at="2025-01-02T12:00:00",
               dataset_version="v1", source_id="recipe-1", source_url="https://example.test/recipe",
               source_accessed_at="2025-01-02", ingredient_evidence="Bahan tersedia",
               cause_ingredient="telur", categories_reviewed="1", conflict_resolved="true",
               cross_contact_reviewed="true", cross_contact_status="Risiko terkendali", notes="Ditinjau")
    with pytest.raises(ValueError, match="Pengelola boleh mencatat"):
        validate_row(row, food, allergen)
