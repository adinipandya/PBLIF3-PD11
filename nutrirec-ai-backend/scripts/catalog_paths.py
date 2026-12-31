"""Canonical active catalog and private historical snapshots for research scripts."""
from __future__ import annotations

import os
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = BACKEND_ROOT.parent
ACTIVE_FOOD_CATALOG = REPOSITORY_ROOT / "data" / "Dataset_makanan.xlsx"

# Katalog operasional aplikasi.
OPERATIONAL_FOOD_CATALOG = REPOSITORY_ROOT / "data" / "DatasetMakanan.csv"

# Snapshot sumber model dan penelitian.
MODEL_SOURCE_CATALOG = ACTIVE_FOOD_CATALOG


PRIVATE_ARCHIVE_ROOT = Path(
    os.environ.get(
        "NUTRIREC_PRIVATE_ARCHIVE",
        str(Path.home() / "NutriRec-AI-Private-Archive"),
    )
).expanduser()
CATALOG_SNAPSHOT_DIR = PRIVATE_ARCHIVE_ROOT / "Datasets" / "catalog-snapshots" / "2026-12-15"
HISTORICAL_FIX_CATALOG = CATALOG_SNAPSHOT_DIR / "Dataset_makanan_fix.xlsx"
HISTORICAL_V2_CATALOG = CATALOG_SNAPSHOT_DIR / "Dataset_makanan_v2.xlsx"
HISTORICAL_REVISI_CATALOG = CATALOG_SNAPSHOT_DIR / "Dataset_makanan_revisi.xlsx"

_LEGACY_ARCHIVE_PATHS = {
    "data/Dataset_makanan_fix.xlsx": HISTORICAL_FIX_CATALOG,
    "data/Dataset_makanan_v2.xlsx": HISTORICAL_V2_CATALOG,
    "nutrirec-ai-backend/data/Dataset_makanan_revisi.xlsx": HISTORICAL_REVISI_CATALOG,
}


def resolve_manifest_path(path_text: str, repository_root: Path) -> Path:
    """Resolve provenance paths, including legacy in-repository catalog paths."""
    if path_text.startswith("private_archive/"):
        return PRIVATE_ARCHIVE_ROOT / path_text.removeprefix("private_archive/")
    if path_text in _LEGACY_ARCHIVE_PATHS:
        return _LEGACY_ARCHIVE_PATHS[path_text]
    return repository_root / path_text


def provenance_path(path: Path, repository_root: Path) -> str:
    """Serialize path without exposing absolute home paths in manifests."""
    resolved = path.resolve()
    try:
        return resolved.relative_to(repository_root.resolve()).as_posix()
    except ValueError:
        try:
            return "private_archive/" + resolved.relative_to(PRIVATE_ARCHIVE_ROOT.resolve()).as_posix()
        except ValueError as exc:
            raise ValueError(f"Sumber di luar repository dan arsip privat tidak didukung: {resolved}") from exc


def require_catalog(path: Path, purpose: str) -> Path:
    """Fail clearly if a historical private snapshot is unavailable; never substitute."""
    if not path.is_file():
        raise FileNotFoundError(
            f"Katalog untuk {purpose} tidak tersedia: {path}. "
            "Jangan menggantinya dengan katalog aktif karena dapat mengubah provenance."
        )
    return path
