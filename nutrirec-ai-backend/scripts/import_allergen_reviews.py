"""Transactional, dry-run-first CSV/Excel import of owner and expert allergen reviews."""
from __future__ import annotations

import argparse
import csv
import json
from datetime import date, datetime, timezone
from pathlib import Path
import sys

from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.core.allergen_review import BELUM, kategori_ditinjau
from app.core.config import get_settings
from app.models import Alergen, KandunganAlergen, Makanan

HEADERS = (
    "food_id", "food_name", "allergen_id", "allergen_name", "status", "review_scope",
    "reviewer_id", "reviewer_role", "reviewed_at", "dataset_version", "source_id",
    "source_url", "source_accessed_at", "ingredient_evidence", "cause_ingredient",
    "categories_reviewed", "categories_absent", "conflict_resolved", "cross_contact_reviewed",
    "cross_contact_status", "approval_evidence", "notes",
)
STATUSES = {"Belum diperiksa", "Diperiksa pengelola", "Terverifikasi", "Perlu pemeriksaan lanjutan"}


def read_rows(path: Path) -> list[dict[str, str]]:
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if tuple(reader.fieldnames or ()) != HEADERS:
                raise ValueError("Header CSV review harus cocok persis dengan template 22 kolom.")
            rows = list(reader)
    elif path.suffix.lower() == ".xlsx":
        from openpyxl import load_workbook
        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            if "Verifikasi Alergen" not in workbook.sheetnames:
                raise ValueError("Workbook harus berisi sheet 'Verifikasi Alergen'.")
            sheet = workbook["Verifikasi Alergen"]
            headers = tuple(str(x or "").strip() for x in next(sheet.iter_rows(min_row=1, max_row=1, values_only=True)))
            if headers != HEADERS:
                raise ValueError("Header sheet review harus cocok persis dengan template 22 kolom.")
            rows = [dict(zip(HEADERS, ("" if x is None else str(x).strip() for x in values)))
                    for values in sheet.iter_rows(min_row=2, values_only=True)
                    if any(x is not None and str(x).strip() for x in values)]
        finally:
            workbook.close()
    else:
        raise ValueError("Review hanya mendukung .csv atau .xlsx.")
    if not rows:
        raise ValueError("File review kosong.")
    return rows


def validate_row(row: dict[str, str], food: Makanan, allergen: Alergen) -> dict:
    if int(row["food_id"]) != food.id_makanan or row["food_name"].strip() != food.nama_makanan:
        raise ValueError("ID/nama makanan tidak cocok dengan DB.")
    if int(row["allergen_id"]) != allergen.id_alergen or row["allergen_name"].strip() != allergen.nama_alergen:
        raise ValueError("ID/nama alergen tidak cocok dengan DB.")
    status = row["status"].strip()
    scope = row["review_scope"].strip()
    if status not in STATUSES or scope not in {"pengelola", "ahli"}:
        raise ValueError("status atau review_scope tidak valid.")
    version = row["dataset_version"].strip()
    if version != food.versi_dataset:
        raise ValueError("Versi dataset berubah; pemeriksaan harus diulang.")
    if scope == "pengelola" and status not in {"Diperiksa pengelola", "Perlu pemeriksaan lanjutan"}:
        raise ValueError("Pengelola boleh mencatat Diperiksa pengelola atau Perlu pemeriksaan lanjutan saja.")
    if scope == "ahli" and status != "Terverifikasi":
        raise ValueError("Ruang lingkup ahli harus eksplisit; gunakan status yang sesuai.")
    reviewer = row["reviewer_id"].strip()
    role = row["reviewer_role"].strip()
    cause = row["cause_ingredient"].strip()
    source_id = row["source_id"].strip()
    source_url = row["source_url"].strip()
    ingredient = row["ingredient_evidence"].strip()
    notes = row["notes"].strip()
    if not all((reviewer, role, cause, source_id, source_url, ingredient, notes)):
        raise ValueError("Reviewer, peran, bahan, sumber, URL, bukti komposisi dan catatan wajib.")
    if len(reviewer) > 100 or len(cause) > 300:
        raise ValueError("ID reviewer melebihi 100 atau bahan penyebab melebihi 300 karakter.")
    if not source_url.lower().startswith(("https://", "http://")):
        raise ValueError("source_url harus URL HTTP(S) yang dapat ditelusuri.")
    if status in {"Diperiksa pengelola", "Terverifikasi"}:
        try:
            reviewed_at = datetime.fromisoformat(row["reviewed_at"].strip())
            accessed = date.fromisoformat(row["source_accessed_at"].strip())
        except (ValueError, TypeError) as exc:
            raise ValueError("Tanggal harus ISO; reviewed_at wajib berisi waktu.") from exc
        if reviewed_at.tzinfo is not None or reviewed_at > datetime.now():
            raise ValueError("reviewed_at harus waktu lokal tanpa zona waktu dan tidak di masa depan.")
        if accessed > reviewed_at.date():
            raise ValueError("source_accessed_at tidak boleh setelah tanggal pemeriksaan.")
    else:
        reviewed_at = None
        accessed = None
    if status in {"Diperiksa pengelola", "Terverifikasi"}:
        if not row["source_accessed_at"].strip() or not row["reviewed_at"].strip():
            raise ValueError("Tanggal akses sumber dan pemeriksaan wajib diisi.")
    ids = lambda key: sorted({int(x.strip()) for x in row[key].split(";") if x.strip()})
    def parse_ids(key):
        values = [int(x.strip()) for x in row[key].split(";") if x.strip()]
        if len(values) != len(set(values)):
            raise ValueError(f"{key} tidak boleh memuat ID duplikat.")
        return sorted(values)
    reviewed = parse_ids("categories_reviewed")
    absent = parse_ids("categories_absent")
    if any(x not in range(1, 12) for x in reviewed + absent) or set(absent) - set(reviewed):
        raise ValueError("Kategori harus ID unik 1–11; kategori absen harus sudah ditinjau.")
    try:
        conflict = json.loads(row["conflict_resolved"] or "false")
        cross = json.loads(row["cross_contact_reviewed"] or "false")
    except ValueError as exc:
        raise ValueError("Boolean gunakan true/false JSON.") from exc
    if type(conflict) is not bool or type(cross) is not bool:
        raise ValueError("conflict_resolved dan cross_contact_reviewed wajib true/false.")
    if status in {"Diperiksa pengelola", "Terverifikasi"} and not reviewed:
        raise ValueError("Pemeriksaan harus mencantumkan kategori yang benar-benar ditinjau.")
    if status == "Diperiksa pengelola" and allergen.id_alergen not in reviewed:
        raise ValueError("Alergen relasi ini harus termasuk kategori yang ditinjau.")
    if status == "Terverifikasi":
        if scope != "ahli" or not conflict or not cross or row["cross_contact_status"].strip() != "Risiko terkendali":
            raise ValueError("Persetujuan ahli memerlukan konflik selesai, tinjauan kontak silang dan Risiko terkendali.")
        if not row["approval_evidence"].strip():
            raise ValueError("Bukti persetujuan ahli wajib.")
        if set(reviewed) != set(range(1, 12)):
            raise ValueError("Pemeriksaan alergi ahli harus meninjau seluruh 11 kategori.")
    record = {
        "versi_dataset": version, "reviewer_id": reviewer,
        "ruang_lingkup": scope, "reviewer_role": role,
        "keputusan": "Disetujui" if status == "Terverifikasi" else status, "konflik_selesai": conflict, "kualifikasi": role,
        "review_scope": scope,
        "reviewed_at": reviewed_at.isoformat() if reviewed_at else "",
        "bukti_komposisi": ingredient, "catatan": notes, "bukti_persetujuan": row["approval_evidence"].strip(),
        "sumber_id": source_id, "akses_tanggal": accessed.isoformat() if accessed else "",
        "bahan_ditinjau": reviewed, "id_dinyatakan_tidak_ada": absent,
        "kontaminasi_silang_ditinjau": cross, "status_kontaminasi": row["cross_contact_status"].strip(),
    }
    record["bahan_tidak_ada_ditinjau"] = absent
    record["reviewed_at"] = reviewed_at.isoformat() if reviewed_at else ""
    return {"status_verifikasi": status, "bahan_penyebab": cause,
            "catatan_verifikasi": json.dumps(record, ensure_ascii=False, sort_keys=True),
            "sumber_bukti": source_url, "waktu_verifikasi": reviewed_at, "id_pengelola": reviewer,
            "_source_accessed_at": accessed.isoformat() if accessed else ""}


def sync(path: Path, *, apply: bool, database_url: str | None = None) -> dict:
    rows = read_rows(path)
    engine = create_engine(database_url or get_settings().DATABASE_URL, pool_pre_ping=True)
    try:
        with engine.begin() if apply else engine.connect() as conn:
            if "versi_dataset" not in {c["name"] for c in inspect(conn).get_columns("makanan")}:
                raise ValueError("DB belum memiliki versi_dataset.")
            current = {row["id_makanan"]: row["versi_dataset"] for row in
                       conn.execute(__import__("sqlalchemy").text("SELECT id_makanan, versi_dataset FROM makanan")).mappings()}
            foods = {x.id_makanan: x for x in Session(bind=conn, autoflush=False).scalars(select(Makanan)).all()}
            allergens = {x.id_alergen: x for x in Session(bind=conn, autoflush=False).scalars(select(Alergen)).all()}
            planned, unchanged, errors, seen = [], 0, [], set()
            for number, row in enumerate(rows, 2):
                try:
                    food_id, allergen_id = int(row["food_id"]), int(row["allergen_id"])
                    pair = (food_id, allergen_id)
                    if pair in seen:
                        raise ValueError("pasangan duplikat.")
                    seen.add(pair)
                    food, allergen = foods.get(food_id), allergens.get(allergen_id)
                    if food is None or allergen is None:
                        raise ValueError("ID makanan atau alergen tidak ada di DB.")
                    if food.versi_dataset != current[food_id]:
                        raise ValueError("versi DB berubah selama pembacaan.")
                    values = validate_row(row, food, allergen)
                    old = conn.execute(__import__("sqlalchemy").text(
                        "SELECT status_verifikasi,bahan_penyebab,catatan_verifikasi,sumber_bukti,waktu_verifikasi,id_pengelola "
                        "FROM kandungan_alergen WHERE id_makanan=:food AND id_alergen=:allergen"),
                        {"food": food_id, "allergen": allergen_id}).mappings().first()
                    if old is None:
                        raise ValueError("relasi belum ada; sinkronisasi tidak menambahkan atau menghapus pasangan.")
                    if old["status_verifikasi"] == "Terverifikasi" and values["status_verifikasi"] != "Terverifikasi":
                        raise ValueError("penurunan status akan menghapus approval; gunakan pemeriksaan terpisah.")
                    if old["status_verifikasi"] in {"Diperiksa pengelola", "Terverifikasi"}:
                        old_review = json.loads(old["catatan_verifikasi"] or "{}")
                        if old_review.get("reviewer_id") != values["id_pengelola"] and values["id_pengelola"] != old["id_pengelola"]:
                            raise ValueError("pergantian reviewer tidak menimpa bukti; buat prosedur audit lanjutan.")
                        if (old["status_verifikasi"] == "Terverifikasi"
                                and values["status_verifikasi"] != "Terverifikasi"):
                            raise ValueError("bukti ahli tersimpan; perubahan status turun tidak diizinkan.")
                        if (old["status_verifikasi"] == "Terverifikasi"
                                and old["catatan_verifikasi"] != values["catatan_verifikasi"]):
                            raise ValueError("bukti ahli sudah tersimpan dan tidak boleh ditimpa.")
                    comparable = {key: value for key, value in values.items() if not key.startswith("_")}
                    stored_time = old["waktu_verifikasi"]
                    if isinstance(stored_time, str):
                        stored_time = datetime.fromisoformat(stored_time)
                    scalar_match = all(
                        old[key] == value for key, value in comparable.items()
                        if key not in {"waktu_verifikasi", "catatan_verifikasi"}
                    )
                    # Catatan katalog lama dapat berupa teks bebas, bukan JSON pemeriksaan.
                    if (scalar_match and stored_time == values["waktu_verifikasi"]
                            and json.loads(old["catatan_verifikasi"] or "{}") == json.loads(values["catatan_verifikasi"])):
                        unchanged += 1
                    else:
                        planned.append((pair, comparable))
                except Exception as exc:
                    errors.append(f"Baris {number}: {exc}")
            if errors:
                raise ValueError("Validasi dibatalkan seluruhnya: " + " | ".join(errors))
            if apply:
                for (food_id, allergen_id), values in planned:
                    conn.execute(__import__("sqlalchemy").text(
                        "UPDATE kandungan_alergen SET status_verifikasi=:status_verifikasi,bahan_penyebab=:bahan_penyebab,"
                        "catatan_verifikasi=:catatan_verifikasi,sumber_bukti=:sumber_bukti,waktu_verifikasi=:waktu_verifikasi,"
                        "id_pengelola=:id_pengelola WHERE id_makanan=:food AND id_alergen=:allergen"),
                        {**values, "food": food_id, "allergen": allergen_id})
            return {"rows": len(rows), "planned": len(planned), "unchanged": unchanged, "applied": apply}
    finally:
        engine.dispose()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--apply", action="store_true", help="commit changes; default dry-run")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(sync(args.file, apply=args.apply), ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
