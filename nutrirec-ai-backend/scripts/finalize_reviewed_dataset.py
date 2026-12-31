"""Finalisasi hanya rating yang sudah disetujui reviewer; tidak melakukan training."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import shutil
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "nutrirec-ai-backend"))
from scripts.catalog_paths import ACTIVE_FOOD_CATALOG, resolve_manifest_path  # noqa: E402

DEFAULT_REVIEW = ROOT / "data/survey_versions/survey-v001/review-round-003"
DEFAULT_RUN = ROOT / "data/survey_versions/survey-v001/processing/pd11-r2-cleanup-003"
DEFAULT_FOODS = ACTIVE_FOOD_CATALOG
DEFAULT_OUTPUT = ROOT / "data/survey_versions/survey-v001/finalized-dataset-v002"
ALLOWED = {"PENDING", "APPROVED", "EXCLUDED", "NEEDS_CLARIFICATION"}
FEATURES = ["target_kalori", "prioritas", "status_alergi"] + [f"alergen_{i}" for i in range(1, 12)] + ["kalori_kkal", "protein_g", "karbohidrat_g", "lemak_g"]
# Only non-identifying lineage needed downstream is emitted. Raw IDs, source rows,
# timestamps, survey names and free-text audit details stay in the review package.
METADATA = ["review_record_id", "evaluation_group_id", "food_id", "survey_version", "catalog_version", "preprocessing_version", "rating_original"]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None:
            raise ValueError(f"Header CSV tidak ditemukan: {path.name}")
        return list(reader)


def indexed(rows: list[dict], field: str) -> dict[str, dict]:
    result = {}
    for row in rows:
        key = row.get(field, "").strip()
        if not key or key in result:
            raise ValueError(f"Kunci {field} kosong atau duplikat")
        result[key] = row
    return result


def require_decision(row: dict | None, context: str) -> tuple[bool, str]:
    if row is None:
        return False, f"keputusan_{context}_hilang"
    decision = row.get("reviewer_decision", "").strip().upper()
    if decision not in ALLOWED:
        return False, f"status_{context}_tidak_valid"
    if decision != "APPROVED":
        return False, f"{decision.lower()}_{context}"
    if not row.get("reviewer_reason", "").strip() or not row.get("reviewer_evidence", "").strip():
        return False, f"bukti_atau_alasan_{context}_kosong"
    return True, ""


def verify_lineage(review_manifest: dict, run_manifest: dict, run_dir: Path, foods_path: Path) -> None:
    """Require an explicit, hash-verifiable review -> processing -> catalog lineage."""
    lineage = review_manifest.get("lineage")
    if not isinstance(lineage, dict):
        raise ValueError("Manifest review tidak memiliki lineage eksplisit; buat run dan paket review baru")
    if lineage.get("run_id") != run_manifest.get("run_id"):
        raise ValueError("run_id pada lineage review tidak cocok dengan processing run")
    if lineage.get("processing_manifest_sha256") != digest(run_dir / "processing_manifest.json"):
        raise ValueError("Hash processing manifest tidak cocok dengan lineage review")
    if lineage.get("catalog_sha256") != digest(foods_path):
        raise ValueError("Hash katalog tidak cocok dengan lineage review")
    if run_manifest.get("foods_sha256") != digest(foods_path):
        raise ValueError("Katalog berbeda dari yang digunakan processing run; proses ulang dengan katalog eksplisit")
    catalog_version = lineage.get("catalog_version")
    if not catalog_version or catalog_version != run_manifest.get("catalog_version"):
        raise ValueError("Versi katalog lineage kosong atau tidak cocok dengan processing run")
    if lineage.get("survey_version") != run_manifest.get("dataset_version"):
        raise ValueError("Versi survei lineage tidak cocok dengan processing run")
    if lineage.get("source_sha256") != run_manifest.get("source_sha256"):
        raise ValueError("Hash snapshot survei lineage tidak cocok dengan processing run")
    if not lineage.get("preprocessing_version") or lineage.get("preprocessing_version") != run_manifest.get("aturan_seleksi"):
        raise ValueError("Versi preprocessing lineage kosong atau tidak cocok dengan processing run")
    authorization = lineage.get("authorization", {})
    if authorization.get("status") != "USER_CONFIRMED_AUTHORIZATION_AND_METHODOLOGICAL_DECISIONS":
        raise ValueError("Cakupan otorisasi survei belum dikonfirmasi pengguna")
    if authorization.get("independently_verified") is not False:
        raise ValueError("Status bukti otorisasi tidak boleh diklaim terverifikasi independen tanpa bukti")
    if run_manifest.get("status") != "selesai" or run_manifest.get("siap_training") is not False:
        raise ValueError("Processing run tidak lengkap atau mengklaim siap_training")
    expected_outputs = run_manifest.get("output_sha256", {})
    for relative, expected in expected_outputs.items():
        output = run_dir / relative
        if not output.is_file() or digest(output) != expected:
            raise ValueError(f"Hash output processing run tidak cocok: {relative}")


def food_catalog(path: Path) -> dict[str, dict]:
    book = load_workbook(path, data_only=True, read_only=True)
    try:
        sheet = book["Dataset"]
        it = iter(sheet.values)
        header = [str(v).strip() if v is not None else "" for v in next(it)]
        needed = ["NO", "NAMA MAKANAN", "KALORI (kkal)", "PROTEIN (g)", "KARBO (g)", "LEMAK (g)", "PORSI"]
        if any(header.count(col) != 1 for col in needed):
            raise ValueError("Kolom katalog tidak lengkap/universal")
        items = {}
        for values in it:
            if not any(v is not None for v in values):
                continue
            row = dict(zip(header, values))
            raw_id = row["NO"]
            if isinstance(raw_id, bool) or not isinstance(raw_id, (int, float)) or not math.isfinite(raw_id) or int(raw_id) != raw_id or raw_id <= 0:
                raise ValueError("ID makanan katalog tidak valid")
            key = str(int(raw_id))
            if key in items:
                raise ValueError("ID makanan katalog duplikat")
            for col in needed[2:6]:
                value = row[col]
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                    raise ValueError(f"Nilai gizi tidak valid pada ID {key}: {col}")
            if not str(row["NAMA MAKANAN"]).strip() or not str(row["PORSI"]).strip():
                raise ValueError(f"Nama/porsi kosong pada ID {key}")
            items[key] = row
        return items
    finally:
        book.close()


def stable_groups(candidate_report: dict, responses: list[dict]) -> dict[str, str]:
    parent = {row["submission_uid"]: row["submission_uid"] for row in responses}

    def find(uid: str) -> str:
        while parent[uid] != uid:
            uid = parent[uid]
        return uid

    for group in candidate_report.get("kelompok_jawaban_identik_dengan_uid", []):
        members = [r["submission_uid"] for r in group if r.get("submission_uid") in parent]
        for member in members[1:]:
            left, right = find(members[0]), find(member)
            parent[max(left, right)] = min(left, right)
    components = defaultdict(list)
    for uid in sorted(parent):
        components[find(uid)].append(uid)
    output = {}
    for members in components.values():
        group_id = "G" + hashlib.sha256("\n".join(members).encode()).hexdigest()[:20]
        for uid in members:
            output[uid] = group_id
    return output


def build_rows(review_dir: Path, run_dir: Path, foods_path: Path) -> tuple[list[dict], list[dict], dict]:
    manifest_review_path = review_dir / "review_manifest.json"
    review_manifest = json.loads(manifest_review_path.read_text(encoding="utf-8"))
    review_hashes = review_manifest.get("hash_review_files")
    if not isinstance(review_hashes, dict) or not review_hashes:
        raise ValueError("Manifest review tidak memiliki hash artefak keputusan")
    for name, expected in review_hashes.items():
        if Path(name).name != name:
            raise ValueError("Path artefak review tidak valid")
        artifact = review_dir / name
        if not artifact.is_file() or digest(artifact) != expected:
            raise ValueError(f"Hash artefak review berubah: {name}")
    expected_hashes = review_manifest.get("hash_sumber", {})
    for rel, expected in expected_hashes.items():
        source = resolve_manifest_path(rel, ROOT)
        if not source.is_file() or digest(source) != expected:
            raise ValueError(f"Hash sumber berubah sejak paket review: {rel}")
    run_manifest = json.loads((run_dir / "processing_manifest.json").read_text(encoding="utf-8"))
    verify_lineage(review_manifest, run_manifest, run_dir, foods_path)
    if digest(foods_path) != review_manifest.get("hash_katalog_fix_review"):
        raise ValueError("Hash katalog pada paket review berubah; buat paket review baru dan review ulang")
    candidate_original = read_csv(run_dir / "candidate/survey_candidate.csv")
    response_original = read_csv(run_dir / "processed/survey_responses.csv")
    report = json.loads((run_dir / "candidate/survey_candidate_report.json").read_text(encoding="utf-8"))
    source_excluded = read_csv(run_dir / "candidate/survey_excluded.csv") if (run_dir / "candidate/survey_excluded.csv").is_file() else []
    original_by_id = {}
    for row in candidate_original:
        uid, item = row.get("submission_uid", ""), row.get("nomor_makanan_sumber", "")
        candidate_id = "RATE-" + hashlib.sha256(f"{uid}|{item}".encode()).hexdigest()[:20].upper()
        if candidate_id in original_by_id:
            raise ValueError("ID rating sumber duplikat")
        original_by_id[candidate_id] = row
    review_candidates = indexed(read_csv(review_dir / "candidate_review.csv"), "candidate_review_id")
    if set(review_candidates) != set(original_by_id):
        raise ValueError("Review candidate tidak sama dengan kandidat sumber; ada baris hilang/tambahan")
    if run_manifest.get("jumlah_penilaian") != len(candidate_original) + len(source_excluded):
        raise ValueError("Partisi kandidat dan pengecualian awal tidak merekonsiliasi jumlah rating sumber")

    submissions = indexed(read_csv(review_dir / "submission_review_decisions.csv"), "submission_key")
    # candidate_review_groups.csv is a derived summary, not a second approval gate.
    # For backward compatibility its presence is tolerated but never overrides the
    # canonical decision in submission_review_decisions.csv.
    mapping_rows = indexed(read_csv(review_dir / "food_mapping_review.csv"), "food_review_key")
    nutrition_rows = indexed(read_csv(review_dir / "nutrition_allergen_review.csv"), "food_review_key")
    conflict_rows = indexed(read_csv(review_dir / "allergy_conflict_review.csv"), "submission_key")
    low_rows = indexed(read_csv(review_dir / "low_rating_review.csv"), "candidate_review_id")
    balanced_decisions = read_csv(review_dir / "balanced_priority_review.csv")
    balanced = balanced_decisions[0] if len(balanced_decisions) == 1 else None
    foods = food_catalog(foods_path)
    eval_group = stable_groups(report, response_original)
    response_by_uid = {r["submission_uid"]: r for r in response_original}
    allergen_options = {
        "1": "telur", "2": "kedelai", "3": "jagung", "4": "kelapa", "5": "ayam", "6": "daging sapi",
        "7": "gandum", "8": "kacang-kacangan", "9": "udang/seafood", "10": "ikan", "11": "beras",
    }
    target_values = {"1": "Rendah", "2": "Sedang", "3": "Tinggi"}
    priority_values = {"1": "Protein", "2": "Karbohidrat", "3": "Lemak", "4": "Seimbang (tidak ada prioritas khusus)"}
    profile_allergy = {"Tidak ada alergi": False, "Ya, memiliki alergi": True}
    output, excluded = [], []
    seen_interactions = set()

    # Reconcile ratings removed by the original candidate-building checks.
    # They remain outside the training table; submission decisions distinguish
    # conflict exclusions from unresolved mapping/context cases.
    source_excluded_ids = set()
    for source in source_excluded:
        uid, item = source.get("submission_uid", ""), source.get("nomor_makanan_sumber", "")
        cid = "RATE-" + hashlib.sha256(f"{uid}|{item}".encode()).hexdigest()[:20].upper()
        if not uid or cid in source_excluded_ids or cid in original_by_id:
            raise ValueError("Rating sumber yang dikecualikan kosong, duplikat, atau tumpang tindih kandidat")
        source_excluded_ids.add(cid)
        key = review_key(uid)
        decision = submissions.get(key, {}).get("reviewer_decision", "PENDING").strip().upper()
        status = "EXCLUDED" if decision == "EXCLUDED" else "PENDING"
        mapping = mapping_rows.get(f"FOOD-{item}") or {}
        approved_id = mapping.get("id_makanan_katalog_fix_disetujui", "").strip()
        excluded.append({
            "candidate_review_id": cid,
            "evaluation_group_id": eval_group.get(uid, ""),
            "food_id": approved_id if status == "EXCLUDED" else "",
            "status": status,
            "alasan_dikecualikan": source.get("alasan_pengecualian", "") or "ditahan_pada_pemeriksaan_awal",
        })

    for cid, review_row in review_candidates.items():
        source = original_by_id[cid]
        uid, food_source_id = source["submission_uid"], source.get("nomor_makanan_sumber", "")
        raw_key = review_key(uid)
        reasons = []
        # Integrity: only decision columns may be edited; copied raw values must remain byte-for-byte equivalent.
        compare = {"response_id_anonim": source.get("response_id", ""), "rating_asli": source.get("rating_asli", ""), "rating_1_4": source.get("rating", ""), "nama_makanan_survei": source.get("nama_makanan_survei", ""), "id_makanan_katalog_run_lama": source.get("id_makanan_katalog", "")}
        if any(review_row.get(k, "") != v for k, v in compare.items()):
            raise ValueError(f"Data sumber pada review berubah; hanya kolom keputusan boleh diedit: {cid}")
        if source.get("status") != "lolos_pemeriksaan_dasar":
            reasons.append("tidak_lolos_pemeriksaan_dasar")
        if source.get("status_eksploratif") != "perlu_tinjau":
            reasons.append("status_eksploratif_sumber_tidak_sesuai")
        try:
            rating = int(source["rating"])
        except (KeyError, ValueError):
            rating = 0
        if rating not in {1, 2, 3, 4} or source.get("rating_asli", "").split(" = ", 1)[0] != str(rating):
            reasons.append("rating_asli_tidak_valid")

        sub_decision = submissions.get(raw_key)
        ok, why = require_decision(sub_decision, "kiriman")
        if not ok:
            reasons.append(why)
        conflict = "konflik_tanpa_alergi_dengan_pilihan" in source.get("penanda_kiriman", "")
        if conflict:
            ok, why = require_decision(conflict_rows.get(raw_key), "konflik_alergi")
            if not ok:
                reasons.append(why)
        if rating == 1 and source.get("status_alergi") == "Tidak ada alergi":
            ok, why = require_decision(low_rows.get(cid), "rating_rendah")
            if not ok:
                reasons.append(why)

        food_key = f"FOOD-{food_source_id}"
        mapping = mapping_rows.get(food_key)
        nutrition = nutrition_rows.get(food_key)
        for decision_row, context in ((mapping, "pemetaan"),):
            ok, why = require_decision(decision_row, context)
            if not ok:
                reasons.append(why)
        if nutrition and "nutrition_feature_decision" in nutrition:
            feature_decision = {
                "reviewer_decision": nutrition.get("nutrition_feature_decision", ""),
                "reviewer_reason": nutrition.get("nutrition_feature_reason", ""),
                "reviewer_evidence": nutrition.get("nutrition_feature_evidence", ""),
            }
            ok, why = require_decision(feature_decision, "fitur_nutrisi")
        else:
            # Legacy package compatibility: old combined approval is accepted only
            # as an explicit nutrition feature decision; it never verifies safety.
            ok, why = require_decision(nutrition, "fitur_nutrisi")
        if not ok:
            reasons.append(why)
        balanced_choice = "Seimbang" in source.get("prioritas_asli", "")
        if balanced_choice:
            ok, why = require_decision(balanced, "definisi_seimbang")
            if not ok:
                reasons.append(why)

        override = review_row.get("reviewer_decision_override", "").strip().upper()
        if override:
            if override not in ALLOWED:
                reasons.append("status_override_rating_tidak_valid")
            elif override != "APPROVED":
                reasons.append(f"{override.lower()}_rating_individual")
            elif not review_row.get("reviewer_reason", "").strip() or not review_row.get("reviewer_evidence", "").strip():
                reasons.append("bukti_atau_alasan_rating_individual_kosong")

        approved_food_id = (mapping or {}).get("id_makanan_katalog_fix_disetujui", "").strip()
        food = foods.get(approved_food_id)
        if not approved_food_id or food is None:
            reasons.append("id_makanan_fix_disetujui_tidak_valid")
        elif (mapping or {}).get("nama_katalog_fix", "").strip() != str(food["NAMA MAKANAN"]).strip():
            reasons.append("nama_katalog_fix_tidak_cocok_id")
        if nutrition and food and nutrition.get("id_makanan", "").strip() != approved_food_id:
            reasons.append("id_data_gizi_tidak_cocok")

        target_id, priority_id = source.get("target_kalori_id", ""), source.get("prioritas_id", "")
        target, priority = target_values.get(target_id), priority_values.get(priority_id)
        allergy_status = source.get("status_alergi", "")
        if target is None:
            reasons.append("target_kalori_tidak_valid")
        if priority is None:
            reasons.append("prioritas_tidak_valid")
        if allergy_status not in profile_allergy:
            reasons.append("status_alergi_tidak_valid")
        ids = [token for token in source.get("alergen_ids", "").split(";") if token]
        if len(ids) != len(set(ids)) or any(token not in allergen_options for token in ids):
            reasons.append("id_alergen_tidak_valid")
        if allergy_status == "Tidak ada alergi" and ids:
            reasons.append("konflik_alergi_belum_diselesaikan")
        if allergy_status == "Ya, memiliki alergi" and not ids:
            reasons.append("profil_alergi_tanpa_pilihan")

        candidate = {**source, **review_row}
        if reasons:
            submission_status = (submissions.get(raw_key) or {}).get("reviewer_decision", "PENDING").strip().upper()
            excluded.append({"candidate_review_id": cid, "evaluation_group_id": eval_group.get(uid, ""), "food_id": approved_food_id if submission_status == "EXCLUDED" else "", "status": "EXCLUDED" if submission_status == "EXCLUDED" else "PENDING", "alasan_dikecualikan": ";".join(sorted(set(reasons)))})
            continue
        interaction = (uid, int(approved_food_id))
        if interaction in seen_interactions:
            raise ValueError("Pasangan kiriman-menu duplikat")
        seen_interactions.add(interaction)
        # Construct the model table using verified Fix catalog attributes, never the old exploratory copy.
        allergen_ids = set(ids)
        output.append({
            "target_kalori": target,
            "prioritas": priority,
            "status_alergi": profile_allergy[allergy_status],
            **{f"alergen_{i}": int(str(i) in allergen_ids) for i in range(1, 12)},
            "kalori_kkal": float(food["KALORI (kkal)"]),
            "protein_g": float(food["PROTEIN (g)"]),
            "karbohidrat_g": float(food["KARBO (g)"]),
            "lemak_g": float(food["LEMAK (g)"]),
            "y": rating,
            "review_record_id": cid,
            "evaluation_group_id": eval_group[uid],
            "food_id": int(approved_food_id),
            "survey_version": source.get("dataset_version", ""),
            "catalog_version": run_manifest.get("catalog_version", ""),
            "preprocessing_version": run_manifest.get("aturan_seleksi", ""),
            "rating_original": rating,
        })

    reconciled_ids = [row["review_record_id"] for row in output] + [row["candidate_review_id"] for row in excluded]
    if len(reconciled_ids) != run_manifest.get("jumlah_penilaian") or len(reconciled_ids) != len(set(reconciled_ids)):
        raise ValueError("Rekonsiliasi rating akhir gagal: jumlah tidak sesuai atau ada rating terhitung ganda")

    counts = Counter(str(row["y"]) for row in output)
    class_groups = {label: len({row["evaluation_group_id"] for row in output if row["y"] == int(label)}) for label in map(str, range(1, 5))}
    targets = {value: len({r["evaluation_group_id"] for r in output if r["target_kalori"] == value}) for value in ("Rendah", "Sedang", "Tinggi")}
    priorities = {value: len({r["evaluation_group_id"] for r in output if r["prioritas"] == value}) for value in ("Protein", "Karbohidrat", "Lemak", "Seimbang (tidak ada prioritas khusus)")}
    allergy = {str(value): len({r["evaluation_group_id"] for r in output if r["status_alergi"] == value}) for value in (0, 1)}
    readiness_gaps = []
    if not output:
        readiness_gaps.append("tidak_ada_rating_yang_lolos_semua_persetujuan")
    for label, group_count in class_groups.items():
        if group_count < 2:
            readiness_gaps.append(f"rating_{label}_kurang_dari_2_kelompok")
    for label, group_count in targets.items():
        if group_count < 2:
            readiness_gaps.append(f"target_{label}_kurang_dari_2_kelompok")
    for label, group_count in priorities.items():
        if group_count < 2:
            readiness_gaps.append(f"prioritas_{label}_kurang_dari_2_kelompok")
    for label, group_count in allergy.items():
        if group_count < 2:
            readiness_gaps.append(f"status_alergi_{label}_kurang_dari_2_kelompok")
    readiness = {
        "jumlah_rating_disetujui_dan_valid": len(output),
        "jumlah_kelompok": len({r["evaluation_group_id"] for r in output}),
        "distribusi_rating": {str(label): counts.get(str(label), 0) for label in range(1, 5)},
        "kelompok_per_rating": class_groups,
        "kelompok_per_target_kalori": targets,
        "kelompok_per_prioritas": priorities,
        "kelompok_per_status_alergi": allergy,
        "minimum_kelompok_per_kategori_untuk_memungkinkan_train_test": 2,
        "status": "READY_FOR_TRAINING" if not readiness_gaps else "NOT_READY_FOR_TRAINING",
        "alasan_belum_siap": readiness_gaps,
    }
    return output, excluded, readiness


def review_key(uid: str) -> str:
    return "SUB-" + hashlib.sha256(uid.encode("utf-8")).hexdigest()[:16].upper()


def finalize(review_dir: Path, run_dir: Path, foods_path: Path, output_dir: Path) -> dict:
    if output_dir.exists():
        raise ValueError("Direktori output sudah ada; tidak akan menimpa")
    rows, excluded, readiness = build_rows(review_dir, run_dir, foods_path)
    run_manifest = json.loads((run_dir / "processing_manifest.json").read_text(encoding="utf-8"))
    review_manifest = json.loads((review_dir / "review_manifest.json").read_text(encoding="utf-8"))
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".finalize-stage-", dir=output_dir.parent))
    try:
        if rows:
            with (stage / "survey_training_final.csv").open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=FEATURES + ["y"] + METADATA)
                writer.writeheader()
                writer.writerows(rows)
        with (stage / "excluded_or_pending.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            fields = ["candidate_review_id", "evaluation_group_id", "food_id", "status", "alasan_dikecualikan"]
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(excluded)
        payload = {
            "status": readiness["status"],
            "siap_training": readiness["status"] == "READY_FOR_TRAINING",
            "training_dijalankan": False,
            "active_model_diubah": False,
            "jumlah_rating_approved_dan_valid": len(rows),
            "jumlah_rating_tidak_lolos_gate": len(excluded),
            "jumlah_rating_excluded": sum(1 for row in excluded if row.get("status") == "EXCLUDED"),
            "jumlah_rating_pending": sum(1 for row in excluded if row.get("status") == "PENDING"),
            "rekonsiliasi_rating": {
                "jumlah_rating_sumber": run_manifest.get("jumlah_penilaian"),
                "approved": len(rows),
                "pending": sum(1 for row in excluded if row.get("status") == "PENDING"),
                "excluded": sum(1 for row in excluded if row.get("status") == "EXCLUDED"),
                "unik_dan_seimbang": len(rows) + len(excluded) == run_manifest.get("jumlah_penilaian"),
            },
            "readiness": readiness,
            "hash_katalog_fix": digest(foods_path),
            "catalog_version": run_manifest.get("catalog_version"),
            "survey_version": run_manifest.get("dataset_version"),
            "hash_processing_manifest": digest(run_dir / "processing_manifest.json"),
            "hash_review_manifest": digest(review_dir / "review_manifest.json"),
            "hash_review_files": review_manifest["hash_review_files"],
            "allergen_safety_review_status": "NOT_VERIFIED_PENDING_EVIDENCE",
            "hash_output": {p.name: digest(p) for p in stage.iterdir()},
        }
        (stage / "finalization_manifest.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if output_dir.exists():
            raise ValueError("Direktori output muncul sebelum publish; tidak menimpa")
        os.rename(stage, output_dir)
        return payload
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-dir", type=Path, default=DEFAULT_REVIEW)
    parser.add_argument("--run-dir", type=Path, default=DEFAULT_RUN)
    parser.add_argument("--foods", type=Path, default=DEFAULT_FOODS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)
    try:
        result = finalize(args.review_dir, args.run_dir, args.foods, args.output_dir)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        print(f"Gagal: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
