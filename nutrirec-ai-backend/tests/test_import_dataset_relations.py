from app.models.alergen import Alergen, KandunganAlergen
from scripts.import_dataset import tambahkan_relasi_alergen_baru


def test_importer_preserves_existing_verification_and_only_adds_missing_pair(
    seed_makanan,
):
    db = seed_makanan
    existing = db.get(KandunganAlergen, (3, 1))
    existing.status_verifikasi = "Terverifikasi"
    existing.sumber_bukti = "bukti yang sudah ada"
    existing.id_pengelola = "pengelola-sebelumnya"
    old_note = existing.catatan_verifikasi
    db.flush()

    allergens = {
        item.nama_alergen: item
        for item in db.query(Alergen).all()
    }
    added = tambahkan_relasi_alergen_baru(
        db,
        3,
        ["Telur", "Ayam"],
        allergens,
        "catatan dari dataset",
    )
    db.flush()

    assert added == 1
    assert existing.status_verifikasi == "Terverifikasi"
    assert existing.sumber_bukti == "bukti yang sudah ada"
    assert existing.id_pengelola == "pengelola-sebelumnya"
    assert existing.catatan_verifikasi == old_note
    new_relation = db.get(KandunganAlergen, (3, allergens["Ayam"].id_alergen))
    assert new_relation.status_verifikasi == "Belum diverifikasi"
    assert db.query(KandunganAlergen).filter_by(id_makanan=3).count() == 3


def test_legacy_import_does_not_replace_unlisted_pairs(seed_makanan, monkeypatch, food_csv):
    from sqlalchemy.orm import Session
    from scripts import import_dataset_backup as legacy
    from scripts.import_dataset import baca_dataset

    row = baca_dataset(str(food_csv))[2]
    row.update(M='ayam; Ayam', O='Terverifikasi')
    monkeypatch.setattr(legacy, 'baca_dataset', lambda _: [row])
    monkeypatch.setattr(legacy, 'SessionLocal', lambda: Session(bind=seed_makanan.connection()))
    legacy.jalankan_impor('fixture.xlsx')
    links = seed_makanan.query(KandunganAlergen).filter_by(id_makanan=3).all()
    assert {link.id_alergen for link in links} == {1, 2, 3}
    assert all(link.status_verifikasi == 'Belum diverifikasi' for link in links)
