"""Synthetic-only regression tests for consent-gated survey finalization lineage."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pytest
from openpyxl import Workbook

from scripts import finalize_reviewed_dataset as finalizer


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path: Path, rows: list[dict]) -> None:
    fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def make_synthetic_case(tmp_path: Path, submission_decision: str = "APPROVED"):
    run = tmp_path / "run"
    (run / "candidate").mkdir(parents=True)
    (run / "processed").mkdir()
    candidate = {
        "submission_uid": "SYNTHETIC-UID-001", "nomor_makanan_sumber": "1",
        "response_id": "SYNTHETIC-R1", "source_row": "2", "dataset_version": "survey-synthetic-v1",
        "form_version": "form-synthetic-v1", "source_namespace": "synthetic-fixture",
        "status": "lolos_pemeriksaan_dasar", "status_eksploratif": "perlu_tinjau",
        "rating": "4", "rating_asli": "4 = Suka", "nama_makanan_survei": "Menu Sintetis",
        "id_makanan_katalog": "1", "penanda_kiriman": "", "penanda_penilaian": "",
        "target_kalori_id": "2", "prioritas_id": "1", "status_alergi": "Tidak ada alergi",
        "alergen_ids": "",
    }
    write_csv(run / "candidate/survey_candidate.csv", [candidate])
    write_csv(run / "processed/survey_responses.csv", [{"submission_uid": candidate["submission_uid"]}])
    (run / "candidate/survey_candidate_report.json").write_text(
        json.dumps({"kelompok_jawaban_identik_dengan_uid": []}), encoding="utf-8"
    )
    foods = tmp_path / "foods.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Dataset"
    sheet.append(["NO", "NAMA MAKANAN", "KALORI (kkal)", "PROTEIN (g)", "KARBO (g)", "LEMAK (g)", "PORSI"])
    sheet.append([1, "Menu Sintetis", 100, 10, 12, 3, "100 g"])
    workbook.save(foods)

    run_manifest = {
        "status": "selesai", "run_id": "run-synthetic-v1", "dataset_version": "survey-synthetic-v1",
        "catalog_version": "food-synthetic-v1", "foods_sha256": sha(foods),
        "source_sha256": "a" * 64, "aturan_seleksi": "selection-synthetic-v1",
        "preprocessing_version": "selection-synthetic-v1", "siap_training": False,
        "jumlah_penilaian": 1,
        "authorization": {"status": "USER_CONFIRMED_AUTHORIZATION_AND_METHODOLOGICAL_DECISIONS", "independently_verified": False},
        "output_sha256": {
            name: sha(run / name) for name in (
                "candidate/survey_candidate.csv", "processed/survey_responses.csv",
                "candidate/survey_candidate_report.json",
            )
        },
    }
    manifest_path = run / "processing_manifest.json"
    manifest_path.write_text(json.dumps(run_manifest), encoding="utf-8")

    submission_key = finalizer.review_key(candidate["submission_uid"])
    candidate_id = "RATE-" + hashlib.sha256(
        f"{candidate['submission_uid']}|{candidate['nomor_makanan_sumber']}".encode()
    ).hexdigest()[:20].upper()
    review = tmp_path / "review"
    review.mkdir()
    write_csv(review / "candidate_review.csv", [{
        "candidate_review_id": candidate_id, "submission_key": submission_key,
        "response_id_anonim": candidate["response_id"], "rating_asli": candidate["rating_asli"],
        "rating_1_4": candidate["rating"], "nama_makanan_survei": candidate["nama_makanan_survei"],
        "id_makanan_katalog_run_lama": candidate["id_makanan_katalog"],
        "reviewer_decision_override": "", "reviewer_reason": "", "reviewer_evidence": "",
    }])
    write_csv(review / "submission_review_decisions.csv", [{
        "submission_key": submission_key, "reviewer_decision": submission_decision,
        "reviewer_reason": "synthetic decision" if submission_decision == "APPROVED" else "",
        "reviewer_evidence": "synthetic://evidence" if submission_decision == "APPROVED" else "",
    }])
    # Deliberately contradictory derived summary proves it is not a duplicate approval gate.
    write_csv(review / "candidate_review_groups.csv", [{
        "submission_key": submission_key, "reviewer_decision": "EXCLUDED",
        "reviewer_reason": "derived summary only", "reviewer_evidence": "synthetic://summary",
    }])
    decision = {"reviewer_decision": "APPROVED", "reviewer_reason": "synthetic evidence", "reviewer_evidence": "synthetic://evidence"}
    write_csv(review / "food_mapping_review.csv", [{
        "food_review_key": "FOOD-1", **decision,
        "id_makanan_katalog_fix_disetujui": "1", "nama_katalog_fix": "Menu Sintetis",
    }])
    write_csv(review / "nutrition_allergen_review.csv", [{"food_review_key": "FOOD-1", "id_makanan": "1", **decision}])
    write_csv(review / "allergy_conflict_review.csv", [])
    write_csv(review / "low_rating_review.csv", [])
    write_csv(review / "balanced_priority_review.csv", [{"reviewer_decision": "PENDING"}])
    review_manifest = {
        "hash_sumber": {}, "hash_katalog_fix_review": sha(foods),
        "lineage": {
            "run_id": run_manifest["run_id"], "survey_version": run_manifest["dataset_version"],
            "catalog_version": run_manifest["catalog_version"], "catalog_sha256": sha(foods),
            "processing_manifest_sha256": sha(manifest_path),
            "source_sha256": run_manifest["source_sha256"],
            "preprocessing_version": run_manifest["preprocessing_version"],
            "authorization": run_manifest["authorization"],
        },
        "hash_review_files": {path.name: sha(path) for path in review.glob("*.csv")},
    }
    (review / "review_manifest.json").write_text(json.dumps(review_manifest), encoding="utf-8")
    return run, foods, review, run_manifest, review_manifest


def test_synthetic_finalizer_uses_canonical_submission_review_and_private_output(tmp_path):
    run, foods, review, _, _ = make_synthetic_case(tmp_path)
    output = tmp_path / "final"
    result = finalizer.finalize(review, run, foods, output)
    assert result["jumlah_rating_approved_dan_valid"] == 1
    assert result["siap_training"] is False
    with (output / "survey_training_final.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert rows[0]["y"] == "4"
    assert rows[0]["rating_original"] == "4"
    assert rows[0]["food_id"] == "1"
    assert not ({"response_id", "source_row", "nama_makanan_survei", "timestamp", "submission_uid"} & set(rows[0]))
    with (output / "excluded_or_pending.csv").open(encoding="utf-8-sig", newline="") as stream:
        excluded_fields = set(next(csv.DictReader(stream), {}))
    assert not ({"response_id_anonim", "nama_makanan_survei", "rating_asli"} & excluded_fields)


@pytest.mark.parametrize("decision", ["PENDING", "EXCLUDED", "NEEDS_CLARIFICATION"])
def test_synthetic_finalizer_rejects_non_approved_submission(tmp_path, decision):
    run, foods, review, _, _ = make_synthetic_case(tmp_path, decision)
    rows, excluded, readiness = finalizer.build_rows(review, run, foods)
    assert rows == []
    assert len(excluded) == 1
    assert f"{decision.lower()}_kiriman" in excluded[0]["alasan_dikecualikan"]
    assert readiness["status"] == "NOT_READY_FOR_TRAINING"


def test_synthetic_finalizer_rejects_catalog_lineage_mismatch(tmp_path):
    run, foods, review, _, review_manifest = make_synthetic_case(tmp_path)
    review_manifest["lineage"]["catalog_sha256"] = "0" * 64
    (review / "review_manifest.json").write_text(json.dumps(review_manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="Hash katalog"):
        finalizer.build_rows(review, run, foods)


def test_synthetic_finalizer_rejects_missing_lineage_version(tmp_path):
    run, foods, review, _, review_manifest = make_synthetic_case(tmp_path)
    review_manifest["lineage"]["catalog_version"] = ""
    (review / "review_manifest.json").write_text(json.dumps(review_manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="Versi katalog lineage"):
        finalizer.build_rows(review, run, foods)


def test_synthetic_finalizer_rejects_review_file_changed_after_manifest(tmp_path):
    run, foods, review, _, _ = make_synthetic_case(tmp_path)
    with (review / "submission_review_decisions.csv").open("a", encoding="utf-8") as stream:
        stream.write("tampered")
    with pytest.raises(ValueError, match="Hash artefak review berubah"):
        finalizer.build_rows(review, run, foods)

