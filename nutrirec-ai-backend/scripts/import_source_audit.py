"""Dry-run-first sync for online academic source-audit metadata (not allergen approval)."""
from __future__ import annotations
import argparse
import csv
from datetime import date
import json
from pathlib import Path
import sys
from urllib.parse import urlparse

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Connection

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DEFAULT_FILE = ROOT / "docs" / "NutriRec_Audit_52.csv"
REQUIRED = ("food_id", "food_name", "allergen_id", "allergen_name", "dataset_version", "catatan_katalog", "dukungan_sumber", "keterangan", "url_nutrinusa", "tanggal_telaah", "cakupan")
ALLOWED = {"Tag eksplisit", "Nama atau uraian", "Belum pasti"}


def read_audit(path: Path, *, require_full: bool = True) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != REQUIRED:
            raise ValueError("Header audit tidak cocok dengan skema 11 kolom yang diwajibkan.")
        rows = list(reader)
    if require_full and len(rows) != 52:
        raise ValueError(f"Audit harus berisi 52 baris relasi; ditemukan {len(rows)}.")
    if not require_full and not rows:
        raise ValueError("Audit kosong.")
    return rows


# Selisih katalog food-v2-demo-PD11-R2; label CSV masukan bukan izin melewati relasi.
EXCEL_ONLY = {(5, 8), (7, 2), (7, 4), (7, 8), (8, 2), (9, 1), (10, 2), (12, 2), (16, 8), (20, 2)}
SCHEMA = {
    "makanan": {"id_makanan", "nama_makanan", "versi_dataset"},
    "alergen": {"id_alergen", "nama_alergen"},
    "kandungan_alergen": {"id_makanan", "id_alergen", "status_verifikasi", "status_sumber",
                          "sumber_katalog", "url_sumber_katalog", "tanggal_telaah_sumber", "catatan_sumber"},
}


def _prepare(conn: Connection, path: Path, require_full: bool) -> tuple[dict, list[dict]]:
    rows = read_audit(path, require_full=require_full)
    errors, changes, missing_excel_only = [], [], []
    support_counts = {value: 0 for value in sorted(ALLOWED)}
    summary = {"rows": len(rows), "pairs": 0, "updates": 0, "unchanged": 0,
               "missing_excel_only": missing_excel_only, "support_counts": support_counts, "errors": errors}
    inspector = inspect(conn)
    for table, required in SCHEMA.items():
        columns = {item["name"] for item in inspector.get_columns(table)} if inspector.has_table(table) else set()
        if required - columns:
            errors.append(f"Periksa migration 0008; {table}: kolom hilang: " + ", ".join(sorted(required - columns)))
    if errors:
        return summary, changes
    foods = {int(r[0]): (r[1], r[2]) for r in conn.execute(text("SELECT id_makanan,nama_makanan,versi_dataset FROM makanan"))}
    allergens = {int(r[0]): r[1] for r in conn.execute(text("SELECT id_alergen,nama_alergen FROM alergen"))}
    db_pairs = {(int(r[0]), int(r[1])): r for r in conn.execute(text("SELECT id_makanan,id_alergen,status_verifikasi,status_sumber,sumber_katalog,url_sumber_katalog,tanggal_telaah_sumber,catatan_sumber FROM kandungan_alergen"))}
    seen = set()
    for number, row in enumerate(rows, 2):
        try:
            if None in row or None in row.values():
                raise ValueError("jumlah kolom tidak valid")
            row = {key: value.strip() for key, value in row.items()}
            food_id, allergen_id = int(row["food_id"]), int(row["allergen_id"])
            pair = food_id, allergen_id
            if pair in seen:
                raise ValueError("pasangan ID duplikat")
            seen.add(pair)
            food = foods.get(food_id)
            if food is None or food[0] != row["food_name"].strip():
                raise ValueError("ID/nama makanan tidak cocok dengan DB")
            if allergens.get(allergen_id) != row["allergen_name"].strip():
                raise ValueError("ID/nama alergen tidak cocok dengan DB")
            if food[1] != row["dataset_version"].strip():
                raise ValueError("versi dataset tidak cocok dengan DB")
            if row["dukungan_sumber"].strip() not in ALLOWED:
                raise ValueError("kategori dukungan sumber tidak valid")
            expected = "Excel saja" if pair in EXCEL_ONLY else "Excel dan CSV"
            if row["catatan_katalog"] != expected:
                raise ValueError("catatan_katalog tidak cocok dengan rekonsiliasi")
            parsed = urlparse(row["url_nutrinusa"].strip())
            if parsed.scheme != "https" or parsed.netloc != "nutrinusa.id" or not parsed.path.startswith("/kalori/"):
                raise ValueError("URL harus HTTPS NutriNusa /kalori/")
            reviewed = date.fromisoformat(row["tanggal_telaah"].strip())
            if reviewed > date.today():
                raise ValueError("tanggal telaah berada di masa depan")
            if not row["keterangan"].strip() or not row["cakupan"].strip():
                raise ValueError("keterangan dan cakupan wajib diisi")
            existing = db_pairs.get(pair)
            support_counts[row["dukungan_sumber"]] += 1
            if existing is None:
                if pair not in EXCEL_ONLY:
                    raise ValueError(f"relasi {pair} tidak ada di DB")
                missing_excel_only.append({"food_id": food_id, "food_name": food[0],
                                           "allergen_id": allergen_id, "allergen_name": allergens[allergen_id]})
                continue
            note = json.dumps({"keterangan": row["keterangan"], "cakupan": row["cakupan"]},
                              ensure_ascii=False, sort_keys=True)
            values = (row["dukungan_sumber"], expected, row["url_nutrinusa"], reviewed.isoformat(), note)
            if tuple(existing[3:6]) + (str(existing[6]), existing[7]) == values:
                summary["unchanged"] += 1
            else:
                changes.append({"food": food_id, "allergen": allergen_id, "support": row["dukungan_sumber"],
                                "catalog": expected, "url": row["url_nutrinusa"], "date": reviewed, "note": note})
        except (ValueError, TypeError, KeyError) as exc:
            errors.append(f"baris {number}: {exc}")
    if db_pairs.keys() - seen:
        errors.append(f"pasangan DB di luar audit: {sorted(db_pairs.keys() - seen)}")
    if require_full and seen - db_pairs.keys() not in (set(), EXCEL_ONLY):
        errors.append("Selisih harus kosong atau tepat 10 pasangan Excel saja.")
    summary.update(pairs=len(seen), db_pairs=len(db_pairs), updates=len(changes))
    return summary, changes


def plan(conn: Connection, path: Path, *, require_full: bool = True) -> dict:
    return _prepare(conn, path, require_full)[0]


def apply(conn: Connection, path: Path, *, require_full: bool = True) -> dict:
    summary, changes = _prepare(conn, path, require_full)
    if summary["errors"]:
        raise ValueError("Import dibatalkan; " + " | ".join(summary["errors"]))
    statement = text("""
        UPDATE kandungan_alergen
        SET status_sumber=:support, sumber_katalog=:catalog, url_sumber_katalog=:url,
            tanggal_telaah_sumber=:date, catatan_sumber=:note
        WHERE id_makanan=:food AND id_alergen=:allergen
    """)
    # SQLite legacy tidak memulai transaksi fisik untuk SELECT sebelum SAVEPOINT.
    if changes:
        if conn.dialect.name == "sqlite" and not conn.connection.driver_connection.in_transaction:
            conn.exec_driver_sql("BEGIN")
        with conn.begin_nested():
            for values in changes:
                if conn.execute(statement, values).rowcount != 1:
                    raise ValueError("Import dibatalkan; relasi DB berubah selama penulisan.")
    summary["written"] = len(changes)
    return summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="commit in one DB transaction; default dry-run")
    mode.add_argument("--dry-run", action="store_true", help="validate and report without writes (default)")
    args = parser.parse_args(argv)
    from app.core.config import get_settings, normalize_database_url
    engine = None
    try:
        engine = create_engine(normalize_database_url(get_settings().DATABASE_URL), pool_pre_ping=True)
        with (engine.begin() if args.apply else engine.connect()) as conn:
            result = apply(conn, args.file) if args.apply else plan(conn, args.file)
        print(json.dumps({**result, "applied": args.apply}, ensure_ascii=False, indent=2))
        return 2 if result["errors"] else 0
    except Exception as exc:
        print(f"ERROR: {exc if engine is not None and isinstance(exc, ValueError) else type(exc).__name__}", file=sys.stderr)
        return 2
    finally:
        if engine is not None:
            engine.dispose()

if __name__ == "__main__":
    raise SystemExit(main())
