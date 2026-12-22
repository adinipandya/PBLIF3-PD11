"""Local hybrid inference backed by the saved exploratory Random Forest artifact."""

from functools import lru_cache
import hashlib
import json
import logging
from pathlib import Path
import sys

import numpy as np
from sqlalchemy.orm import Session

from app.services.makanan_service import urutkan_katalog_kandidat
from app.models.referensi import PrioritasNutrisi, TargetKalori
from app.core.recommendation_rules import NUTRIENT_PRIORITIES
from app.core.config import get_settings

# Keep research-only modules out of the API import path. These adapters load
# them only if a configured local model is actually used.
LABELS = (1, 2, 3, 4)


def _load_model_context(*args, **kwargs):
    from scripts.demo_ml_exploratory import _load_model_context as load_context

    return load_context(*args, **kwargs)


def _runtime_features():
    from scripts.prepare_ml_features import FEATURES

    return FEATURES


def input_features(*args, **kwargs):
    from scripts.demo_ml_exploratory import input_features as make_features

    return make_features(*args, **kwargs)


def class_probabilities(*args, **kwargs):
    from scripts.demo_ml_exploratory import class_probabilities as probabilities

    return probabilities(*args, **kwargs)

ALPHA = 0.5
MODEL_NAME = "Random Forest"
REPO_ROOT = Path(__file__).resolve().parents[3]
MODEL_DIR = REPO_ROOT / "data/experiments/survey-v001/ml-eval-exploratory-001"
EXPERIMENT_ID = "pd11-r2-cleanup-003"
CANDIDATE_MODEL_DIR = REPO_ROOT / "data/survey_versions/survey-v001/phase5-rf-training-002"
CANDIDATE_MODEL_ID = "pd11-phase5-rf-exploratory-002"
CANDIDATE_MODEL_FILE = "rf-phase5-model-a-unweighted.joblib"
CATALOG_PATH = REPO_ROOT / "data/Dataset_makanan.xlsx"
SPLIT_MANIFEST_PATH = REPO_ROOT / "data/survey_versions/survey-v001/phase4-grouped-split-001/split_manifest.json"
SURVEY_PATH = REPO_ROOT / "data/survey_versions/survey-v001/finalized-dataset-v002/survey_training_final.csv"
INTEGRATION_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config/phase7/model_integration.json"
EXPERIMENTAL_WARNING = (
    "Hybrid memakai artefak ML eksploratif, bukan model produksi; skor bukan "
    "probabilitas, saran medis, atau jaminan keamanan alergi."
)
logger = logging.getLogger(__name__)


class HybridModelUnavailableError(RuntimeError):
    """The saved exploratory pipeline or its metadata cannot be used."""


class HybridScoringError(RuntimeError):
    """A recommendation score violates the service's numeric contract."""


def _hybrid_content_score(row: dict, priority: str) -> float:
    """Return the hybrid CB component on 0–100, respecting survey semantics."""
    if priority == "Seimbang":
        # In the survey/model, Seimbang means no macro is prioritized.
        # Hybrid therefore uses calorie fit only; legacy CB scoring is untouched.
        score = float(row["skor_kalori"]) * 100.0
    elif priority in NUTRIENT_PRIORITIES:
        score = float(row["skor_content_based"])
    else:
        raise ValueError("Prioritas nutrisi tidak dikenali.")
    if not np.isfinite(score) or not 0.0 <= score <= 100.0:
        raise HybridScoringError("Komponen content-based hybrid tidak valid.")
    return score


@lru_cache(maxsize=1)
def _load_saved_model():
    """Load and validate the saved pipeline once; inference never fits a model."""
    try:
        manifest, model_path, config, model = _load_model_context(MODEL_DIR, MODEL_NAME)
        if manifest.get("source_run_id") != EXPERIMENT_ID:
            raise ValueError("Artefak model bukan berasal dari eksperimen yang diharapkan.")
    except Exception as exc:
        # joblib/sklearn can raise several exception types for truncated or
        # incompatible artifacts; expose one safe API-level failure instead.
        raise HybridModelUnavailableError("Artefak model hybrid lokal tidak valid atau tidak tersedia.") from exc
    return config, model


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


@lru_cache(maxsize=2)
def _load_phase5_candidate(model_dir: str):
    """Load Phase 5 run 002 only after validating its local provenance contract."""
    try:
        import joblib
        import numpy
        import sklearn

        folder = Path(model_dir).resolve()
        manifest_path = folder / "model_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        integration = json.loads(INTEGRATION_CONFIG_PATH.read_text(encoding="utf-8"))
        candidate_contract = integration.get("candidate", {})
        if manifest.get("experiment_id") != CANDIDATE_MODEL_ID:
            raise ValueError("Experiment ID kandidat tidak sesuai")
        if manifest.get("status") != "exploratory_evaluation_only_not_production_validation":
            raise ValueError("Status model kandidat tidak sesuai")
        if manifest.get("do_not_commit_or_upload") is not True:
            raise ValueError("Kebijakan artefak privat tidak ditemukan")

        files = {
            CANDIDATE_MODEL_FILE: "model_sha256",
            "feature_schema.json": "feature_schema_sha256",
            "preprocessing.json": "preprocessing_config_sha256",
            "experiment_config.json": None,
        }
        pinned_hashes = candidate_contract.get("runtime_artifact_sha256", {})
        for filename, manifest_key in files.items():
            path = folder / filename
            if not path.is_file():
                raise ValueError(f"Artefak kandidat tidak lengkap: {filename}")
            expected = manifest.get(manifest_key) if manifest_key else manifest.get("outputs_sha256", {}).get(filename)
            pinned = pinned_hashes.get(filename)
            if not expected or expected != pinned or _sha256(path) != expected:
                raise ValueError(f"Checksum kandidat tidak cocok: {filename}")

        schema = json.loads((folder / "feature_schema.json").read_text(encoding="utf-8"))
        config = json.loads((folder / "experiment_config.json").read_text(encoding="utf-8"))
        if schema.get("feature_order") != _runtime_features():
            raise ValueError("Schema/urutan 18 fitur kandidat tidak cocok dengan adapter API")
        if config.get("target", {}).get("labels") != list(LABELS):
            raise ValueError("Konfigurasi eksperimen tidak mendeklarasikan label rating 1–4")
        if schema.get("target", {}).get("allowed_values") != list(LABELS):
            raise ValueError("Label target kandidat bukan rating 1–4")
        if manifest.get("source_catalog_sha256") != _sha256(CATALOG_PATH):
            raise ValueError("Katalog aktif tidak cocok dengan katalog sumber model kandidat")
        # In a minimal runtime image the respondent-level survey/split are omitted.
        # Their already-reviewed SHA-256 provenance is pinned in the checked-in
        # integration contract; if source files are present locally, hash them too.
        lineage = candidate_contract.get("source_lineage_sha256", {})
        source_checks = (
            (SPLIT_MANIFEST_PATH, "phase4_split_manifest.json", "phase4_split_manifest_sha256"),
            (SURVEY_PATH, "survey_training_final.csv", "source_survey_sha256"),
        )
        for source_path, lineage_key, manifest_key in source_checks:
            recorded = manifest.get(manifest_key)
            pinned = lineage.get(lineage_key)
            if not recorded or recorded != pinned:
                raise ValueError(f"Lineage sumber tidak cocok: {lineage_key}")
            if source_path.is_file() and _sha256(source_path) != recorded:
                raise ValueError(f"Hash sumber lokal tidak cocok: {lineage_key}")
        trained_python = str(manifest.get("python_version", ""))
        if tuple(trained_python.split(".")[:2]) != tuple(sys.version.split(".")[:2]):
            raise ValueError("Versi Python mayor/minor tidak cocok dengan artefak")
        if manifest.get("scikit_learn_version") != sklearn.__version__ or config.get("scikit_learn_version") != sklearn.__version__:
            raise ValueError("Versi scikit-learn tidak cocok dengan artefak")
        if config.get("joblib_version") != joblib.__version__:
            raise ValueError("Versi joblib tidak cocok dengan artefak")
        if config.get("numpy_version") != numpy.__version__:
            raise ValueError("Versi NumPy tidak cocok dengan artefak")

        model = joblib.load(folder / CANDIDATE_MODEL_FILE)
        steps = getattr(model, "named_steps", {})
        if list(steps) != ["input", "preprocess", "model"]:
            raise ValueError("Pipeline kandidat tidak memuat input/preprocess/model")
        classes = getattr(steps["model"], "classes_", None)
        if classes is None or list(classes) != list(LABELS):
            raise ValueError("Urutan kelas model bukan [1, 2, 3, 4]")
        if not callable(getattr(model, "predict", None)) or not callable(getattr(model, "predict_proba", None)):
            raise ValueError("Pipeline kandidat tidak menyediakan predict dan predict_proba")
        runtime_config = {
            "source_run_id": CANDIDATE_MODEL_ID,
            "model_file": CANDIDATE_MODEL_FILE,
            "model_sha256": manifest["model_sha256"],
            "feature_schema_sha256": manifest["feature_schema_sha256"],
            "dataset_version": "food-v2-demo-PD11-R2",
        }
        return runtime_config, model
    except HybridModelUnavailableError:
        raise
    except Exception as exc:
        raise HybridModelUnavailableError(
            "Kandidat Random Forest Phase 5 run 002 tidak valid atau tidak kompatibel."
        ) from exc


def _active_model_profile():
    settings = get_settings()
    profile = settings.HYBRID_MODEL_PROFILE.strip().lower()
    if profile == "cbf":
        return {"source_run_id": "cbf-only"}, None, "CBF-only", profile
    if profile == "legacy":
        config, model = _load_saved_model()
        return config, model, f"{MODEL_NAME}:{config['source_run_id']}", profile
    if profile == "phase5_run_002":
        if settings.DATASET_VERSION != "food-v2-demo-PD11-R2":
            raise HybridModelUnavailableError(
                "Versi dataset yang dikonfigurasi tidak cocok dengan katalog kandidat."
            )
        model_dir = settings.HYBRID_MODEL_CANDIDATE_DIR or str(CANDIDATE_MODEL_DIR)
        path = Path(model_dir)
        if not path.is_absolute():
            path = REPO_ROOT / path
        config, model = _load_phase5_candidate(str(path.resolve()))
        return config, model, f"Random Forest:{config['source_run_id']}", profile
    raise HybridModelUnavailableError("Profil model hybrid tidak dikenali.")


def _cbf_fallback_result(candidates: list, priority: str, model_version: str) -> dict:
    """Return CBF-only ranking without weakening the already-applied filters."""
    ranked = []
    for row in candidates:
        cb_score = _hybrid_content_score(row, priority)
        ranked.append((cb_score, row))
    ranked.sort(key=lambda item: (-item[0], item[1]["makanan"].id_makanan))
    output = []
    for score_cb, row in ranked[:3]:
        food, nutrition = row["makanan"], row["makanan"].informasi_gizi
        output.append({
            "id_makanan": food.id_makanan,
            "nama_makanan": food.nama_makanan,
            "deskripsi_porsi": food.deskripsi_porsi,
            "berat_porsi_gram": food.berat_porsi_gram,
            "kalori": nutrition.kalori,
            "protein": nutrition.protein,
            "karbohidrat": nutrition.karbohidrat,
            "lemak": nutrition.lemak,
            "skor_content_based": score_cb,
            "skor_ml": None,
            "skor_hybrid": score_cb,
        })
    return {
        "versi_model": model_version,
        "versi_dataset": get_settings().DATASET_VERSION,
        "metode_digunakan": "content_based_fallback",
        "fallback_digunakan": True,
        "jumlah_kandidat": len(output),
        "kandidat": output,
        "pesan_kosong": None if output else "Tidak ada kandidat yang lolos filter.",
    }


def rekomendasi_hybrid(db: Session, permintaan) -> dict:
    """Filter through the canonical CB/allergy service, blend scores, then rank."""
    kandidat_cb = urutkan_katalog_kandidat(db, permintaan)
    settings = get_settings()
    profile = settings.HYBRID_MODEL_PROFILE.strip().lower()
    expected_version = (
        "CBF-only"
        if profile == "cbf"
        else
        f"Random Forest:{CANDIDATE_MODEL_ID}"
        if profile == "phase5_run_002"
        else f"{MODEL_NAME}:{EXPERIMENT_ID}"
    )
    if not kandidat_cb:
        return {
            "versi_model": expected_version,
            "versi_dataset": settings.DATASET_VERSION,
            "metode_digunakan": "hybrid",
            "fallback_digunakan": False,
            "jumlah_kandidat": 0,
            "kandidat": [],
            "pesan_kosong": (
                "Tidak ada kandidat yang lolos filter alergi dan validasi gizi."
            ),
        }

    # Keep one row per food even if a future repository query introduces a join
    # that returns duplicate ORM records.
    kandidat_unik = {}
    for row in kandidat_cb:
        kandidat_unik.setdefault(row["makanan"].id_makanan, row)
    kandidat_cb = list(kandidat_unik.values())

    prioritas = db.get(PrioritasNutrisi, permintaan.prioritas_id)
    if prioritas is None:
        raise ValueError("ID prioritas nutrisi tidak ditemukan.")
    target = db.get(TargetKalori, permintaan.target_kalori_id)
    if target is None:
        raise ValueError("ID target kalori tidak ditemukan.")

    if profile == "cbf":
        return _cbf_fallback_result(kandidat_cb, prioritas.nama_prioritas, "CBF-only")

    try:
        config, model, model_version, _ = _active_model_profile()
    except HybridModelUnavailableError:
        if settings.HYBRID_CBF_FALLBACK:
            logger.exception("Hybrid model unavailable; using explicit CBF fallback.")
            return _cbf_fallback_result(kandidat_cb, prioritas.nama_prioritas, expected_version)
        raise
    alergen_ids = list(permintaan.alergen_ids)
    features = [
        input_features(
            target.nama_kategori,
            prioritas.nama_prioritas,
            "memiliki" if permintaan.status_alergi else "tidak",
            alergen_ids,
            float(row["makanan"].informasi_gizi.kalori),
            float(row["makanan"].informasi_gizi.protein),
            float(row["makanan"].informasi_gizi.karbohidrat),
            float(row["makanan"].informasi_gizi.lemak),
        )
        for row in kandidat_cb
    ]
    feature_order = _runtime_features()
    matrix = np.asarray([[item[name] for name in feature_order] for item in features], dtype=object)
    try:
        raw_predictions = np.asarray(model.predict(matrix))
        numeric_predictions = raw_predictions.astype(float)
        if (
            numeric_predictions.shape != (len(kandidat_cb),)
            or not np.isfinite(numeric_predictions).all()
            or not np.equal(numeric_predictions, np.floor(numeric_predictions)).all()
        ):
            raise ValueError("Model prediction must be a finite integer rating vector")
        predictions = numeric_predictions.astype(int)
        probabilities = np.asarray(class_probabilities(model, matrix), dtype=float)
    except Exception as exc:
        if settings.HYBRID_CBF_FALLBACK:
            logger.exception("Hybrid inference failed; using explicit CBF fallback.")
            return _cbf_fallback_result(kandidat_cb, prioritas.nama_prioritas, model_version)
        raise HybridModelUnavailableError("Model hybrid tersimpan gagal menghasilkan prediksi.") from exc

    expected_probability_shape = (len(kandidat_cb), len(LABELS))
    if predictions.shape != (len(kandidat_cb),) or probabilities.shape != expected_probability_shape:
        if settings.HYBRID_CBF_FALLBACK:
            logger.error("Hybrid inference returned unexpected prediction/probability shape; using CBF fallback.")
            return _cbf_fallback_result(kandidat_cb, prioritas.nama_prioritas, model_version)
        raise HybridModelUnavailableError("Model hybrid menghasilkan bentuk prediksi yang tidak sesuai.")
    if not np.isfinite(probabilities).all() or (probabilities < 0).any():
        if settings.HYBRID_CBF_FALLBACK:
            logger.error("Hybrid inference returned invalid probability values; using CBF fallback.")
            return _cbf_fallback_result(kandidat_cb, prioritas.nama_prioritas, model_version)
        raise HybridModelUnavailableError("Model hybrid menghasilkan probabilitas yang tidak valid.")

    ranked = []
    for row, prediction, class_probs in zip(kandidat_cb, predictions, probabilities):
        if int(prediction) not in LABELS or not np.isclose(class_probs.sum(), 1.0, atol=1e-8):
            if settings.HYBRID_CBF_FALLBACK:
                logger.error("Hybrid inference violated rating/probability contract; using CBF fallback.")
                return _cbf_fallback_result(kandidat_cb, prioritas.nama_prioritas, model_version)
            raise HybridModelUnavailableError("Model hybrid menghasilkan prediksi yang tidak sesuai dengan rating 1–4.")
        expected_rating = float(sum(label * class_probs[label - 1] for label in LABELS))
        score_ml = 100.0 * (expected_rating - 1.0) / 3.0
        score_cb = _hybrid_content_score(row, prioritas.nama_prioritas)
        score_hybrid = ALPHA * score_cb + (1.0 - ALPHA) * score_ml
        if (
            not np.isfinite(score_ml)
            or not 0.0 <= score_ml <= 100.0
            or not np.isfinite(score_hybrid)
            or not 0.0 <= score_hybrid <= 100.0
        ):
            raise HybridScoringError("Skor ML atau hybrid berada di luar kontrak 0–100.")
        ranked.append((score_hybrid, score_cb, score_ml, row))
    ranked.sort(key=lambda item: (-item[0], item[3]["makanan"].id_makanan))

    output = []
    for score_hybrid, score_cb, score_ml, row in ranked[:3]:
        food, nutrition = row["makanan"], row["makanan"].informasi_gizi
        output.append({
            "id_makanan": food.id_makanan,
            "nama_makanan": food.nama_makanan,
            "deskripsi_porsi": food.deskripsi_porsi,
            "berat_porsi_gram": food.berat_porsi_gram,
            "kalori": nutrition.kalori,
            "protein": nutrition.protein,
            "karbohidrat": nutrition.karbohidrat,
            "lemak": nutrition.lemak,
            "skor_content_based": score_cb,
            "skor_ml": score_ml,
            "skor_hybrid": score_hybrid,
        })
    return {
        "versi_model": model_version,
        "versi_dataset": settings.DATASET_VERSION,
        "metode_digunakan": "hybrid",
        "fallback_digunakan": False,
        "jumlah_kandidat": len(output),
        "kandidat": output,
        "pesan_kosong": None,
    }
