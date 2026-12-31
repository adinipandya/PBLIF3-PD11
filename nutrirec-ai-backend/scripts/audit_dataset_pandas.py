"""Read-only Pandas audit for NutriRec food and survey workbooks."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPT_DIR.parent
REPO_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

DEFAULT_FOODS = REPO_DIR / "data" / "Dataset_makanan.xlsx"
DEFAULT_SURVEY = REPO_DIR / "data" / "NutriRec-AI (Jawaban).xlsx"
NUTRIENT_COLUMNS = ("KALORI (KKAL)", "PROTEIN (G)", "KARBO (G)", "LEMAK (G)")
FOOD_REQUIRED = ("NO", "NAMA MAKANAN", *NUTRIENT_COLUMNS, "PORSI")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def display_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.isoformat()
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    return value if isinstance(value, (str, int, float, bool)) else str(value)


def inspect_excel(path: Path, sheet: str, *, header: int = 0) -> tuple[pd.DataFrame, list[str]]:
    excel = pd.ExcelFile(path, engine="openpyxl")
    try:
        if sheet not in excel.sheet_names:
            raise ValueError(f"Sheet '{sheet}' tidak ditemukan. Sheet tersedia: {', '.join(excel.sheet_names)}")
        frame = pd.read_excel(excel, sheet_name=sheet, header=header, dtype=object)
    finally:
        excel.close()
    # Read a second, headerless view solely to preserve identifiers with leading zeroes.
    raw = pd.read_excel(path, sheet_name=sheet, header=None, dtype=object, engine="openpyxl")
    columns = [str(value).strip() if not pd.isna(value) else "" for value in raw.iloc[header].tolist()]
    body = raw.iloc[header + 1:].copy().reset_index(drop=True)
    body.columns = columns[: len(body.columns)]
    return body, columns


def numeric_audit(frame: pd.DataFrame, column: str) -> dict[str, Any]:
    if column not in frame:
        return {"kolom": column, "status": "belum terverifikasi: kolom tidak ada"}
    raw = frame[column]
    parsed = pd.to_numeric(raw, errors="coerce")
    missing = int(raw.isna().sum())
    failed = raw.notna() & parsed.isna()
    finite = parsed.map(lambda value: math.isfinite(float(value)) if pd.notna(value) else False)
    nonfinite = parsed.notna() & ~finite
    negative = parsed.notna() & finite & parsed.lt(0)
    return {
        "kolom": column,
        "nilai_kosong": missing,
        "gagal_dibaca_sebagai_angka": int(failed.sum()),
        "tidak_finite": int(nonfinite.sum()),
        "negatif": int(negative.sum()),
        "tipe_data_pandas": str(parsed.dtype),
    }


def audit_food_catalog(path: Path) -> dict[str, Any]:
    frame, columns = inspect_excel(path, "Dataset")
    actual_names = {str(column).strip().upper(): column for column in frame.columns}
    aliases = {
        "KALORI (KKAL)": ("KALORI (KKAL)",),
        "PROTEIN (G)": ("PROTEIN (G)",),
        "KARBO (G)": ("KARBO (G)",),
        "LEMAK (G)": ("LEMAK (G)",),
    }
    canonical = {name: next((actual_names[key] for key in aliases.get(name, (name,)) if key in actual_names), None) for name in FOOD_REQUIRED}
    required_missing = [name for name, column in canonical.items() if column is None]
    nutrient_columns = [canonical[name] for name in NUTRIENT_COLUMNS]
    report: dict[str, Any] = {
        "path": str(path.resolve()), "sha256": sha256(path), "sheet": "Dataset",
        "baris": int(len(frame)), "kolom": int(len(columns)),
        "kolom_sumber": columns, "tipe_data": {str(c): str(frame[c].dtype) for c in frame.columns},
        "kolom_wajib_hilang": required_missing,
        "nilai_kosong_per_kolom": {str(c): int(frame[c].isna().sum()) for c in frame.columns},
    }
    id_column = canonical["NO"]
    name_column = canonical["NAMA MAKANAN"]
    nutrient_columns = [canonical[name] for name in NUTRIENT_COLUMNS]
    report["angka_gizi"] = [numeric_audit(frame, column) for column in nutrient_columns if column is not None]
    ids: list[str] = []
    if id_column:
        id_values = frame[id_column].map(lambda value: "" if pd.isna(value) else str(value).strip())
        report["id_kosong"] = int(id_values.eq("").sum())
        report["id_duplikat"] = int(id_values[id_values.ne("")].duplicated(keep=False).sum())
        ids = id_values.tolist()
    else:
        report["id_kosong"] = None
        report["id_duplikat"] = None
    report["nama_duplikat"] = int(frame[name_column].dropna().astype(str).str.strip().str.casefold().duplicated(keep=False).sum()) if name_column else None

    allergen_col = next((actual_names[k] for k in ("ALERGEN", "ALERGEN TERCATAT", "KANDUNGAN ALERGEN") if k in actual_names), None)
    verify_col = next((actual_names[k] for k in ("STATUS AL.", "STATUS ALERGEN", "STATUS VERIFIKASI ALERGEN") if k in actual_names), None)
    if allergen_col:
        tokens = frame[allergen_col].map(lambda value: str(value).strip() if not pd.isna(value) else "")
        report["ringkasan_alergen"] = {
            "kolom_alergen": str(allergen_col), "kolom_status_verifikasi": str(verify_col) if verify_col else None,
            "jumlah_relasi_tercatat": int(tokens.map(lambda value: len([part for part in re.split(r"[,;|]", value) if part.strip()])).sum()),
            "baris_relasi_kosong": int(tokens.eq("").sum()),
            "baris_relasi_kosong_makna": "belum diketahui; tidak disimpulkan bebas alergen",
            "distribusi_status_verifikasi": (frame[verify_col].fillna("(kosong)").astype(str).value_counts(dropna=False).to_dict() if verify_col else "belum terverifikasi: kolom status tidak ada"),
        }
    else:
        report["ringkasan_alergen"] = "belum terverifikasi: kolom alergen tidak teridentifikasi"
    report["_frame"] = frame
    report["_ids"] = ids
    return report


def audit_survey(path: Path, catalog: dict[str, Any]) -> dict[str, Any]:
    from scripts.prepare_survey import REQUIRED_COLUMNS, SHEET_SURVEI, kunci_header_makanan, norm_teks

    frame, columns = inspect_excel(path, SHEET_SURVEI)
    report: dict[str, Any] = {
        "path": str(path.resolve()), "sha256": sha256(path), "sheet": SHEET_SURVEI,
        "baris": int(len(frame)), "kolom": int(len(columns)), "kolom_sumber": columns,
        "tipe_data": {str(c): str(frame[c].dtype) for c in frame.columns},
        "kolom_wajib_hilang": [required for required in REQUIRED_COLUMNS if required not in columns],
        "nilai_kosong_per_kolom": {str(c): int(frame[c].isna().sum()) for c in frame.columns},
    }
    food_headers = [str(column) for column in columns if column and column not in REQUIRED_COLUMNS]
    normalized: dict[str, str | None] = {}
    ambiguous_headers: set[str] = set()
    for header in food_headers:
        key = kunci_header_makanan(header)
        if key in normalized:
            ambiguous_headers.add(key)
        normalized[key] = header
    for key in ambiguous_headers:
        normalized[key] = None
    from scripts.prepare_survey import MAPELANGGAN_MAKANAN_NORMALIZED
    mapping_missing = sorted(set(MAPELANGGAN_MAKANAN_NORMALIZED) - set(normalized))
    mapping_unknown = sorted(set(normalized) - set(MAPELANGGAN_MAKANAN_NORMALIZED))
    food_frame = catalog["_frame"]
    name_col = next((c for c in food_frame.columns if str(c).strip().upper() == "NAMA MAKANAN"), None)
    catalog_names = set(food_frame[name_col].dropna().astype(str).str.strip().str.casefold()) if name_col else set()
    mapping_pairs = []
    for prompt_key, survey_name in MAPELANGGAN_MAKANAN_NORMALIZED.items():
        catalogue_target = str(survey_name).strip()
        source_header = normalized.get(prompt_key)
        catalogue_match = catalogue_target.casefold() in catalog_names
        mapping_pairs.append({"nama_makanan_survei": prompt_key, "nama_target_katalog": catalogue_target,
                              "kolom_survei_ada": source_header is not None,
                              "target_ada_di_katalog": catalogue_match,
                              "status": "sesuai nama terdaftar" if source_header is not None and catalogue_match else "belum terverifikasi / tidak cocok"})
    from scripts.prepare_survey import RATING_PATTERN, parse_rating
    distribution: dict[str, int] = {}
    invalid_rating_cells = 0
    nonempty_rating_cells = 0
    total_ratings = 0
    for prompt in food_headers:
        series = frame[prompt]
        for value in series.dropna():
            nonempty_rating_cells += 1
            parsed = parse_rating(value)
            if parsed.get("status") != "valid":
                invalid_rating_cells += 1
                continue
            rating = str(parsed["rating"])
            distribution[rating] = distribution.get(rating, 0) + 1
            total_ratings += 1
    report.update({
        "kolom_makanan_survei": len(food_headers),
        "kolom_pemetaan_survei_hilang": mapping_missing,
        "kolom_pemetaan_survei_tidak_dikenal": mapping_unknown,
        "mapping_ke_katalog": mapping_pairs,
        "jumlah_mapping_target_tidak_ditemukan": sum(not pair["target_ada_di_katalog"] for pair in mapping_pairs),
        "rating_terbaca_dari_label_1_4": distribution,
        "jumlah_rating_terbaca": total_ratings,
        "sel_rating_tidak_valid_menurut_parser_proyek": invalid_rating_cells,
        "catatan": "Analisis label survei; bukan validasi/persetujuan mapping dan bukan kesimpulan kualitas data.",
    })
    return report


def serializable_report(catalog: dict[str, Any], survey: dict[str, Any] | None) -> dict[str, Any]:
    cat = {k: v for k, v in catalog.items() if not k.startswith("_")}
    return {"versi_pandas": pd.__version__, "katalog": cat, "survei": survey}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--foods", type=Path, default=DEFAULT_FOODS, help="Workbook katalog makanan")
    parser.add_argument("--survey", type=Path, default=DEFAULT_SURVEY, help="Workbook survei (opsional; gunakan --no-survey untuk melewati)")
    parser.add_argument("--no-survey", action="store_true", help="Hanya audit katalog")
    parser.add_argument("--output-dir", type=Path, help="Direktori output baru; tidak menimpa direktori/file existing")
    args = parser.parse_args(argv)
    for path in (args.foods, *(([args.survey]) if not args.no_survey else [])):
        if not path.is_file():
            parser.error(f"File sumber tidak ditemukan: {path}")
    try:
        catalog = audit_food_catalog(args.foods)
        survey = None if args.no_survey else audit_survey(args.survey, catalog)
        output = serializable_report(catalog, survey)
    except (ValueError, KeyError, OSError) as exc:
        print(f"Audit gagal: {exc}", file=sys.stderr)
        return 2
    print(f"NutriRec dataset audit (Pandas {pd.__version__})")
    for label, item in (("Katalog", catalog), ("Survei", survey)):
        if item is None:
            continue
        print(f"\n{label}: {item['path']}\n  SHA-256: {item['sha256']}\n  Sheet/baris/kolom: {item['sheet']} / {item['baris']} / {item['kolom']}")
        print(f"  Kolom wajib hilang: {item['kolom_wajib_hilang'] or 'tidak ada'}")
        print(f"  Nilai kosong per kolom: {item['nilai_kosong_per_kolom']}")
        if label == "Katalog":
            print(f"  ID kosong/duplikat: {item['id_kosong']} / {item['id_duplikat']}")
            print(f"  Audit gizi: {item['angka_gizi']}")
            print(f"  Alergen: {item['ringkasan_alergen']}")
        else:
            print(f"  Pemeriksaan mapping makanan: {len(item['mapping_ke_katalog'])} nama; target katalog hilang={item['jumlah_mapping_target_tidak_ditemukan']}; kolom survei hilang={len(item['kolom_pemetaan_survei_hilang'])}; tidak dikenal={len(item['kolom_pemetaan_survei_tidak_dikenal'])}")
            print(f"  Distribusi rating: {item['rating_terbaca_dari_label_1_4']} (terbaca={item['jumlah_rating_terbaca']}; tidak valid menurut parser proyek={item['sel_rating_tidak_valid_menurut_parser_proyek']})")
    if args.output_dir:
        out_dir = args.output_dir.resolve()
        try:
            out_dir.mkdir(parents=True, exist_ok=False)
        except FileExistsError:
            print(f"Output batal: direktori sudah ada: {out_dir}", file=sys.stderr)
            return 2
        out_path = out_dir / "audit_report.json"
        out_path.write_text(json.dumps(output, ensure_ascii=False, indent=2, default=display_value) + "\n", encoding="utf-8")
        print(f"\nLaporan tersimpan: {out_path}")
    print("\nKeterbatasan: pemeriksaan ini bersifat read-only dan tidak memvalidasi makna kolom di luar aturan eksplisit proyek; hasil tidak memperbaiki atau membuang data.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
