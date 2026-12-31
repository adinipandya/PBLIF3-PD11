import csv

import pytest

from scripts.import_dataset import baca_dataset


HEADERS = [
    "NO",
    "NAMA MAKANAN",
    "KALORI (kkal)",
    "KARBO (g)",
    "LEMAK (g)",
    "PROTEIN (g)",
    "PORSI",
    "KELOMPOK KALORI",
    "% ENERGI PROTEIN",
    "% ENERGI KARBO",
    "% ENERGI LEMAK",
    "PRIORITAS NUTRISI",
    "ALERGEN TERCATAT",
    "STATUS ALERGEN",
]

ROW = [
    "1",
    "Menu Pengujian",
    "336",
    "42,1",
    "12,5",
    "12,6",
    "1 porsi (200 g)",
    "Sedang",
    "15%",
    "50%",
    "35%",
    "Seimbang",
    "telur;kedelai",
    "Terverifikasi",
]


def write_catalog(tmp_path, rows, headers=None):
    path = tmp_path / "catalog.csv"

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(headers or HEADERS)
        writer.writerows(rows)

    return path


def test_csv_decimal_normalization(tmp_path):
    path = write_catalog(tmp_path, [ROW])

    records = baca_dataset(str(path))

    assert len(records) == 1
    assert int(records[0]["A"]) == 1
    assert records[0]["B"] == "Menu Pengujian"
    assert float(records[0]["D"]) == 42.1
    assert float(records[0]["E"]) == 12.5
    assert float(records[0]["F"]) == 12.6


def test_csv_verification_claim_is_never_imported_as_verified(tmp_path):
    path = write_catalog(tmp_path, [ROW])
    record = baca_dataset(str(path))[0]
    assert record["O"] == "Belum diverifikasi"
    assert "status asal: Terverifikasi" in record["P"]


def test_csv_unknown_allergen(tmp_path):
    row = ROW.copy()
    row[12] = "Tidak teridentifikasi"

    path = write_catalog(tmp_path, [row])

    records = baca_dataset(str(path))

    assert not records[0]["M"]


def test_csv_duplicate_id_rejected(tmp_path):
    path = write_catalog(tmp_path, [ROW, ROW])

    with pytest.raises(ValueError):
        baca_dataset(str(path))


def test_csv_invalid_header_rejected(tmp_path):
    headers = HEADERS.copy()
    headers[0] = "INVALID"

    path = write_catalog(tmp_path, [ROW], headers)

    with pytest.raises(ValueError):
        baca_dataset(str(path))


def test_csv_empty_catalog_rejected(tmp_path):
    path = write_catalog(tmp_path, [])

    with pytest.raises(ValueError):
        baca_dataset(str(path))
