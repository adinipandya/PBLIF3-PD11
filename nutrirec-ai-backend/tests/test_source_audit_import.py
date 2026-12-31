import csv
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.models import Alergen, KandunganAlergen, Makanan
from app.models.base import Base
from scripts.import_source_audit import DEFAULT_FILE, apply, plan


@pytest.fixture
def audit_file(artifact_root):
    return artifact_root / 'nutrirec-ai-backend/docs' / DEFAULT_FILE.name


def _engine(path):
    assert path.resolve() == path and not path.exists() and not path.is_symlink()
    engine = create_engine(f"sqlite:///{path}")
    assert engine.dialect.name == "sqlite" and Path(engine.url.database) == path
    return engine


def _db(path):
    engine = _engine(path)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        for aid, name in ((1, "Telur"), (2, "Kedelai")):
            db.add(Alergen(id_alergen=aid, nama_alergen=name, kata_kunci=name.lower()))
        db.flush()
        for fid in (1, 20):
            food = Makanan(id_makanan=fid, nama_makanan="Bihun Goreng Sayur" if fid == 1 else "Capcay Goreng / Kuah (Ayam)", deskripsi_porsi="porsi", sumber_data="nutrinusa", versi_dataset="food-v2-demo-PD11-R2")
            food.kandungan_alergen = [KandunganAlergen(id_alergen=aid, status_verifikasi="Belum diverifikasi") for aid in ((1,2) if fid == 1 else (2,))]
            db.add(food)
        db.commit()
    return engine


def test_audit_validation_and_idempotent_apply(tmp_path, audit_file):
    engine = _db(tmp_path / "source.db")
    audit = audit_file
    rows = list(csv.DictReader(audit.open(encoding="utf-8-sig")))
    subset = [row for row in rows if (int(row["food_id"]), int(row["allergen_id"])) in {(1,1),(1,2),(20,2)}]
    path = tmp_path / "subset.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader(); writer.writerows(subset)
    with engine.connect() as conn:
        result = plan(conn, path, require_full=False)
        assert not result["errors"]
        assert result["updates"] == 3
    with engine.begin() as conn:
        result = apply(conn, path, require_full=False)
        assert result["written"] == 3
    with engine.begin() as conn:
        conn.execute(text("UPDATE kandungan_alergen SET status_verifikasi='Terverifikasi', sumber_bukti='expert proof' WHERE id_makanan=1 AND id_alergen=1"))
    with engine.connect() as conn:
        result = plan(conn, path, require_full=False)
        assert result["updates"] == 0 and result["unchanged"] == 3
    with engine.begin() as conn:
        apply(conn, path, require_full=False)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT status_verifikasi,sumber_bukti,status_sumber FROM kandungan_alergen WHERE id_makanan=1 AND id_alergen=1")).one() == ('Terverifikasi', 'expert proof', 'Tag eksplisit')
        assert conn.execute(text("SELECT status_sumber FROM kandungan_alergen WHERE id_makanan=1 AND id_alergen=1")).scalar_one() == "Tag eksplisit"
    engine.dispose()


def test_audit_duplicate_is_rejected_without_writes(tmp_path, audit_file):
    engine = _db(tmp_path / "duplicate.db")
    source_rows = list(csv.DictReader(audit_file.open(encoding="utf-8-sig")))
    path = tmp_path / "duplicate.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=source_rows[0].keys()); writer.writeheader(); writer.writerows([source_rows[0], source_rows[0]])
    with engine.connect() as conn:
        result = plan(conn, path, require_full=False)
        assert any("duplikat" in error for error in result["errors"])
    engine.dispose()


def test_preflight_before_selecting_missing_columns(tmp_path, audit_file):
    engine = _engine(tmp_path / "legacy.db")
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE kandungan_alergen (id_makanan INTEGER, id_alergen INTEGER)"))
        result = plan(conn, audit_file)
        assert any("0008" in error and "status_sumber" in error for error in result["errors"])
        with pytest.raises(ValueError, match="0008"):
            apply(conn, audit_file)
    engine.dispose()


@pytest.fixture
def catalog(tmp_path, audit_file):
    engine = _engine(tmp_path / "catalog.db")
    with audit_file.open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE makanan (id_makanan INTEGER PRIMARY KEY, nama_makanan TEXT, versi_dataset TEXT)"))
        conn.execute(text("CREATE TABLE alergen (id_alergen INTEGER PRIMARY KEY, nama_alergen TEXT)"))
        conn.execute(text("""CREATE TABLE kandungan_alergen (
            id_makanan INTEGER, id_alergen INTEGER, status_verifikasi TEXT, status_sumber TEXT,
            sumber_katalog TEXT, url_sumber_katalog TEXT, tanggal_telaah_sumber DATE, catatan_sumber TEXT,
            PRIMARY KEY (id_makanan, id_alergen))"""))
        conn.execute(text("INSERT OR IGNORE INTO makanan VALUES (:food_id,:food_name,:dataset_version)"), rows)
        conn.execute(text("INSERT OR IGNORE INTO alergen VALUES (:allergen_id,:allergen_name)"), rows)
        conn.execute(text("INSERT INTO kandungan_alergen (id_makanan,id_alergen) VALUES (:food_id,:allergen_id)"), rows)
        yield conn
    engine.dispose()


def test_excel_only_gap_is_reported_without_creating_pairs(catalog, audit_file):
    assert apply(catalog, audit_file)["written"] == 52
    assert apply(catalog, audit_file)["unchanged"] == 52
    catalog.execute(text("DELETE FROM kandungan_alergen WHERE sumber_katalog='Excel saja'"))
    catalog.execute(text("UPDATE kandungan_alergen SET status_sumber=NULL"))
    result = plan(catalog, audit_file)
    assert not result["errors"] and result["updates"] == 42
    assert len(result["missing_excel_only"]) == 10
    assert {(r["food_id"], r["allergen_id"]) for r in result["missing_excel_only"]} >= {(8, 2), (20, 2)}
    assert catalog.scalar(text("SELECT count(status_sumber) FROM kandungan_alergen")) == 0
    assert apply(catalog, audit_file)["written"] == 42
    assert apply(catalog, audit_file)["unchanged"] == 42
    assert catalog.scalar(text("SELECT count(*) FROM kandungan_alergen")) == 42


def test_unexpected_gap_rejects_whole_import(catalog, audit_file):
    catalog.execute(text("DELETE FROM kandungan_alergen WHERE id_makanan=1 AND id_alergen=1"))
    with pytest.raises(ValueError, match="relasi"):
        apply(catalog, audit_file)
    assert catalog.scalar(text("SELECT count(status_sumber) FROM kandungan_alergen")) == 0


def test_late_write_failure_rolls_back_prior_updates(catalog, audit_file):
    catalog.execute(text("""CREATE TRIGGER ignore_last BEFORE UPDATE ON kandungan_alergen
        WHEN OLD.id_makanan=20 BEGIN SELECT RAISE(IGNORE); END"""))
    with pytest.raises(ValueError, match="berubah"):
        apply(catalog, audit_file)
    assert catalog.scalar(text("SELECT count(status_sumber) FROM kandungan_alergen")) == 0
