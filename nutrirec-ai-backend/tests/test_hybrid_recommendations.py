from types import SimpleNamespace

import numpy as np
import pytest

from app.models.alergen import KandunganAlergen
from app.services import hybrid_service
from tests.test_recommendations import _buat_menu


@pytest.fixture(autouse=True)
def model_directories(monkeypatch, artifact_root):
    for name in ("MODEL_DIR", "CANDIDATE_MODEL_DIR", "CATALOG_PATH", "SPLIT_MANIFEST_PATH", "SURVEY_PATH"):
        relative = getattr(hybrid_service, name).relative_to(hybrid_service.REPO_ROOT)
        monkeypatch.setattr(hybrid_service, name, artifact_root / relative)


class StubPipeline:
    named_steps = {"model": SimpleNamespace(classes_=np.array([1, 2, 3, 4]))}

    def predict(self, matrix):
        self.last_matrix = matrix.copy()
        return np.full(len(matrix), 3)

    def predict_proba(self, matrix):
        return np.tile([0.0, 0.0, 1.0, 0.0], (len(matrix), 1))


def _seed_hybrid_foods(db):
    for food_id, protein in zip(range(101, 106), (24, 22, 20, 18, 16)):
        _buat_menu(db, food_id, f"Menu {food_id}", 400, protein, 40, 10, "Sedang",
                   [3, 1 if food_id == 101 else 2])
    db.flush()


def _patch_model(monkeypatch):
    model = StubPipeline()
    monkeypatch.setattr(
        hybrid_service,
        "_load_saved_model",
        lambda: ({"source_run_id": "pd11-r2-cleanup-003"}, model),
    )
    return model


def _select_phase5_candidate(monkeypatch, *, fallback=False):
    candidate_dir = str(hybrid_service.CANDIDATE_MODEL_DIR.resolve())
    monkeypatch.setattr(
        hybrid_service,
        "get_settings",
        lambda: SimpleNamespace(
            HYBRID_MODEL_PROFILE="phase5_run_002",
            HYBRID_MODEL_CANDIDATE_DIR=candidate_dir,
            HYBRID_CBF_FALLBACK=fallback,
            DATASET_VERSION="food-v2-demo-PD11-R2",
            APP_ENV="development",
            DEMO_MODE=False,
        ),
    )


def _payload(status_alergi=False, alergen_ids=None):
    return {
        "target_kalori_id": 2,
        "prioritas_id": 1,
        "status_alergi": status_alergi,
        "alergen_ids": alergen_ids or [],
    }


def test_phase5_run002_candidate_loads_with_verified_schema_and_infers():
    from scripts.prepare_ml_features import FEATURES

    candidate_dir = hybrid_service.CANDIDATE_MODEL_DIR.resolve()
    config, model = hybrid_service._load_phase5_candidate(str(candidate_dir))
    features = hybrid_service.input_features(
        "Sedang", "Protein", "tidak", [], 342, 27, 4, 22
    )
    matrix = np.asarray([[features[name] for name in FEATURES]], dtype=object)

    prediction = model.predict(matrix)
    probabilities = hybrid_service.class_probabilities(model, matrix)

    assert config["source_run_id"] == "pd11-phase5-rf-exploratory-002"
    assert config["model_sha256"] == "db520a512ae4dfd8d73ea0bf1690644d0b323c1eef4ff50530d1ea47de3eedd3"
    assert len(FEATURES) == 18
    assert prediction.shape == (1,)
    assert int(prediction[0]) in (1, 2, 3, 4)
    assert probabilities.shape == (1, 4)
    assert probabilities[0].sum() == pytest.approx(1.0)


def test_hybrid_endpoint_returns_hybrid_score_and_ranks_top_three(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    _patch_model(monkeypatch)

    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "hybrid_eksploratif"
    assert body["jumlah_kandidat"] == 3
    assert len(body["kandidat"]) == 3
    assert all(
        {"skor_content_based", "skor_ml", "skor_hybrid"} <= item.keys()
        for item in body["kandidat"]
    )
    scores = [item["skor_hybrid"] for item in body["kandidat"]]
    assert scores == sorted(scores, reverse=True)
    assert all(
        item["skor_hybrid"] == pytest.approx(
            body["alpha"] * item["skor_content_based"]
            + (1 - body["alpha"]) * item["skor_ml"]
        )
        for item in body["kandidat"]
    )
    assert all(
        np.isfinite(item[key]) and 0 <= item[key] <= 100
        for item in body["kandidat"]
        for key in ("skor_content_based", "skor_ml", "skor_hybrid")
    )


def test_hybrid_excludes_nasi_putih_but_keeps_other_rice_menus_and_top_three(
    client, db_session, seed_referensi, monkeypatch
):
    _patch_model(monkeypatch)
    _buat_menu(db_session, 14, "Nasi Putih (Dijual Terpisah)", 400, 90, 10, 5, "Sedang")
    _buat_menu(db_session, 106, "Nasi Goreng", 400, 80, 10, 5, "Sedang")
    _buat_menu(db_session, 107, "Nasi Uduk", 400, 70, 10, 5, "Sedang")
    _buat_menu(db_session, 108, "Ayam Panggang", 400, 60, 10, 5, "Sedang")

    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 200
    items = response.json()["kandidat"]
    assert [item["id_makanan"] for item in items] == [106, 107, 108]
    assert all(item["nama_makanan"] != "Nasi Putih (Dijual Terpisah)" for item in items)
    assert any(item["nama_makanan"] == "Nasi Goreng" for item in items)
    assert len(items) == 3


def test_hybrid_allergy_filter_excludes_selected_food(client, db_session, seed_referensi, monkeypatch):
    _seed_hybrid_foods(db_session)
    _patch_model(monkeypatch)

    response = client.post(
        "/api/v1/recommendations/hybrid",
        json=_payload(status_alergi=True, alergen_ids=[1]),
    )

    assert response.status_code == 200
    assert all(item["id_makanan"] != 101 for item in response.json()["kandidat"])


def test_hybrid_returns_successful_empty_result_after_allergen_filter(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    _patch_model(monkeypatch)

    response = client.post(
        "/api/v1/recommendations/hybrid",
        json=_payload(status_alergi=True, alergen_ids=[1, 2]),
    )

    assert response.status_code == 200
    assert response.json()["jumlah_kandidat"] == 0
    assert response.json()["kandidat"] == []
    assert response.json()["pesan_kosong"]
    assert response.json()["alpha"] == hybrid_service.ALPHA


def test_hybrid_seimbang_uses_model_legacy_category_and_returns_scores_0_to_100(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    model = _patch_model(monkeypatch)
    request = _payload()
    request["prioritas_id"] = 4

    response = client.post("/api/v1/recommendations/hybrid", json=request)

    assert response.status_code == 200
    assert model.last_matrix[0, 1] == "Seimbang (tidak ada prioritas khusus)"
    scores = [item["skor_hybrid"] for item in response.json()["kandidat"]]
    assert scores
    assert all(0 <= score <= 100 for score in scores)


def test_saved_random_forest_was_fitted_with_seimbang_and_predicts_it():
    from scripts.demo_ml_exploratory import input_features
    from scripts.prepare_ml_features import FEATURES

    _, model = hybrid_service._load_saved_model()
    legacy_category = "Seimbang (tidak ada prioritas khusus)"
    fitted_categories = model.named_steps["preprocess"].named_transformers_["categorical"].named_steps["encoder"].categories_[1]
    features = input_features("Sedang", "Seimbang", "tidak", [], 400, 20, 35, 10)
    matrix = np.asarray([[features[name] for name in FEATURES]], dtype=object)
    probabilities = hybrid_service.class_probabilities(model, matrix)

    assert legacy_category in fitted_categories
    assert model.predict(matrix)[0] in (1, 2, 3, 4)
    assert probabilities.shape == (1, 4)
    assert probabilities[0].sum() == pytest.approx(1.0)


def test_hybrid_seimbang_content_component_ignores_macro_composition(
    db_session, seed_referensi
):
    from app.services.makanan_service import _baca_nutrisi, get_makanan_detail, hitung_skor_katalog

    _buat_menu(db_session, 201, "Makro A", 400, 30, 20, 5, "Sedang")
    _buat_menu(db_session, 202, "Makro B", 400, 5, 60, 10, "Sedang")
    menu = [get_makanan_detail(db_session, food_id) for food_id in (201, 202)]
    valid = [(food, *_baca_nutrisi(food)) for food in menu]
    legacy_cb, _, _ = hitung_skor_katalog(valid, "Sedang", "Seimbang")

    # Macro composition changes the legacy CB value, but hybrid Seimbang ignores it.
    legacy_scores = [legacy_cb[food.id_makanan]["skor_content_based"] for food in menu]
    hybrid_scores = [
        hybrid_service._hybrid_content_score(legacy_cb[food.id_makanan], "Seimbang")
        for food in menu
    ]

    assert legacy_scores[0] != legacy_scores[1]
    assert hybrid_scores == [100.0, 100.0]
    assert hybrid_service._hybrid_content_score(legacy_cb[201], "Protein") == legacy_scores[0]


def test_hybrid_seimbang_kept_allergen_filter(client, db_session, seed_referensi, monkeypatch):
    _seed_hybrid_foods(db_session)
    _patch_model(monkeypatch)
    request = _payload(status_alergi=True, alergen_ids=[1])
    request["prioritas_id"] = 4

    response = client.post("/api/v1/recommendations/hybrid", json=request)

    assert response.status_code == 200
    assert all(item["id_makanan"] != 101 for item in response.json()["kandidat"])


def test_hybrid_keeps_nutrient_priority_categories(client, db_session, seed_referensi, monkeypatch):
    _seed_hybrid_foods(db_session)
    _patch_model(monkeypatch)

    for target_id in (1, 2, 3):
        for priority_id in (1, 2, 3, 4):
            request = _payload()
            request["target_kalori_id"] = target_id
            request["prioritas_id"] = priority_id
            response = client.post("/api/v1/recommendations/hybrid", json=request)
            assert response.status_code == 200
            assert response.json()["jumlah_kandidat"] == 3


def test_hybrid_returns_503_when_saved_model_is_unavailable(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)

    def unavailable():
        raise hybrid_service.HybridModelUnavailableError("internal detail")

    monkeypatch.setattr(hybrid_service, "_load_saved_model", unavailable)
    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 503
    assert response.json()["detail"] == "Artefak model hybrid lokal tidak siap digunakan."
    assert "internal detail" not in response.text


def test_hybrid_wraps_unexpected_artifact_load_failure_as_503(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    hybrid_service._load_saved_model.cache_clear()

    def broken_loader(*_args, **_kwargs):
        raise EOFError("private artifact detail")

    monkeypatch.setattr(hybrid_service, "_load_model_context", broken_loader)
    try:
        response = client.post("/api/v1/recommendations/hybrid", json=_payload())
    finally:
        hybrid_service._load_saved_model.cache_clear()

    assert response.status_code == 503
    assert response.json()["detail"] == "Artefak model hybrid lokal tidak siap digunakan."
    assert "private artifact detail" not in response.text


def test_hybrid_returns_503_when_inference_raises_unexpected_error(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    model = _patch_model(monkeypatch)

    def broken_predict(_matrix):
        raise TypeError("private inference detail")

    monkeypatch.setattr(model, "predict", broken_predict)
    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 503
    assert response.json()["detail"] == "Artefak model hybrid lokal tidak siap digunakan."
    assert "private inference detail" not in response.text


def test_phase5_candidate_integrates_with_api_without_changing_hybrid_contract(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    candidate_dir = hybrid_service.CANDIDATE_MODEL_DIR.resolve()
    monkeypatch.setattr(
        hybrid_service,
        "get_settings",
        lambda: SimpleNamespace(
            HYBRID_MODEL_PROFILE="phase5_run_002",
            HYBRID_MODEL_CANDIDATE_DIR=str(candidate_dir),
            HYBRID_CBF_FALLBACK=False,
            DATASET_VERSION="food-v2-demo-PD11-R2",
            APP_ENV="development",
            DEMO_MODE=False,
        ),
    )

    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 200
    body = response.json()
    assert body["versi_model"] == "Random Forest:pd11-phase5-rf-exploratory-002"
    assert body["metode_digunakan"] == "hybrid"
    assert body["fallback_digunakan"] is False
    assert body["versi_dataset"] == "food-v2-demo-PD11-R2"
    assert len(body["kandidat"]) == 3
    assert all(item["skor_ml"] is not None for item in body["kandidat"])
    for item in body["kandidat"]:
        assert item["skor_hybrid"] == pytest.approx(
            0.5 * item["skor_content_based"] + 0.5 * item["skor_ml"]
        )
    from scripts.prepare_ml_features import FEATURES
    from scripts.demo_ml_exploratory import LABELS
    _, candidate = hybrid_service._load_phase5_candidate(str(candidate_dir))
    offline_features = [
        hybrid_service.input_features(
            "Sedang", "Protein", "tidak", [],
            float(item["kalori"]), float(item["protein"]),
            float(item["karbohidrat"]), float(item["lemak"]),
        )
        for item in body["kandidat"]
    ]
    matrix = np.asarray([[row[name] for name in FEATURES] for row in offline_features], dtype=object)
    offline_probabilities = hybrid_service.class_probabilities(candidate, matrix)
    offline_ml = [
        100 * (sum(label * row[label - 1] for label in LABELS) - 1) / 3
        for row in offline_probabilities
    ]
    assert [item["skor_ml"] for item in body["kandidat"]] == pytest.approx(offline_ml)


@pytest.mark.parametrize("target_id", [1, 2, 3])
@pytest.mark.parametrize("priority_id", [1, 2, 3, 4])
def test_phase5_candidate_accepts_all_declared_profile_categories(
    target_id, priority_id, client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    _select_phase5_candidate(monkeypatch)
    request = _payload()
    request.update(target_kalori_id=target_id, prioritas_id=priority_id)

    response = client.post("/api/v1/recommendations/hybrid", json=request)

    assert response.status_code == 200
    assert response.json()["jumlah_kandidat"] == 3
    assert response.json()["versi_model"].endswith("pd11-phase5-rf-exploratory-002")


@pytest.mark.parametrize("food_count", [1, 2])
def test_phase5_candidate_supports_fewer_than_three_candidates(
    food_count, client, db_session, seed_referensi, monkeypatch
):
    _select_phase5_candidate(monkeypatch)
    for food_id in range(501, 501 + food_count):
        _buat_menu(db_session, food_id, f"Menu Kandidat {food_id}", 400, 22, 35, 10, "Sedang")
        db_session.get(KandunganAlergen, (food_id, 3)).status_verifikasi = "Terverifikasi"

    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 200
    assert response.json()["jumlah_kandidat"] == food_count
    assert len(response.json()["kandidat"]) == food_count


def test_phase5_candidate_keeps_deterministic_allergen_filter(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    _select_phase5_candidate(monkeypatch)

    response = client.post(
        "/api/v1/recommendations/hybrid",
        json=_payload(status_alergi=True, alergen_ids=[1]),
    )

    assert response.status_code == 200
    assert all(item["id_makanan"] != 101 for item in response.json()["kandidat"])


def test_demo_response_marks_unverified_allergen_limitation(
    client, db_session, seed_referensi, monkeypatch
):
    from app.api.v1 import hybrid as hybrid_api

    _seed_hybrid_foods(db_session)
    _select_phase5_candidate(monkeypatch)
    monkeypatch.setattr(
        hybrid_api,
        "get_settings",
        lambda: SimpleNamespace(APP_ENV="demo", DEMO_MODE=True),
    )

    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 200
    assert "MODE DEMO" in response.json()["peringatan"]
    assert "belum diverifikasi" in response.json()["peringatan"]


def test_candidate_selection_keeps_legacy_profile_as_default(monkeypatch):
    monkeypatch.setattr(
        hybrid_service,
        "get_settings",
        lambda: SimpleNamespace(
            HYBRID_MODEL_PROFILE="legacy",
            HYBRID_MODEL_CANDIDATE_DIR=None,
            HYBRID_CBF_FALLBACK=False,
        ),
    )
    monkeypatch.setattr(
        hybrid_service,
        "_load_saved_model",
        lambda: ({"source_run_id": "pd11-r2-cleanup-003"}, object()),
    )

    config, model, version, profile = hybrid_service._active_model_profile()

    assert profile == "legacy"
    assert version == "Random Forest:pd11-r2-cleanup-003"
    assert model is not None


def test_explicit_cbf_fallback_when_candidate_load_fails_preserves_filter(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    _select_phase5_candidate(monkeypatch, fallback=True)
    monkeypatch.setattr(hybrid_service, "_load_phase5_candidate", lambda _path: (_ for _ in ()).throw(
        hybrid_service.HybridModelUnavailableError("private loader error")
    ))
    response = client.post(
        "/api/v1/recommendations/hybrid",
        json=_payload(status_alergi=True, alergen_ids=[1]),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["metode_digunakan"] == "content_based_fallback"
    assert body["fallback_digunakan"] is True
    assert len(body["kandidat"]) == 3
    assert all(item["id_makanan"] != 101 for item in body["kandidat"])
    assert all(item["skor_ml"] is None for item in body["kandidat"])
    assert all(item["skor_hybrid"] == item["skor_content_based"] for item in body["kandidat"])


def test_cbf_profile_skips_model_loading_and_returns_explicit_fallback(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    settings = SimpleNamespace(
        HYBRID_MODEL_PROFILE="cbf",
        HYBRID_CBF_FALLBACK=True,
        DATASET_VERSION="synthetic-test-catalog",
    )
    monkeypatch.setattr(hybrid_service, "get_settings", lambda: settings)
    monkeypatch.setattr(
        hybrid_service,
        "_active_model_profile",
        lambda: pytest.fail("CBF profile must not attempt to load a model"),
    )

    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 200
    body = response.json()
    assert body["versi_model"] == "CBF-only"
    assert body["metode_digunakan"] == "content_based_fallback"
    assert body["fallback_digunakan"] is True
    assert body["jumlah_kandidat"] == 3
    assert all(item["skor_ml"] is None for item in body["kandidat"])


def test_explicit_cbf_fallback_when_model_inference_fails(client, db_session, seed_referensi, monkeypatch):
    _seed_hybrid_foods(db_session)
    _select_phase5_candidate(monkeypatch, fallback=True)

    class FailingPipeline:
        def predict(self, _matrix):
            raise RuntimeError("private model failure")

        def predict_proba(self, _matrix):
            raise RuntimeError("private model failure")

    monkeypatch.setattr(
        hybrid_service,
        "_active_model_profile",
        lambda: ({"source_run_id": "pd11-phase5-rf-exploratory-002"}, FailingPipeline(), "RF:run002", "phase5_run_002"),
    )

    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 200
    assert response.json()["fallback_digunakan"] is True
    assert response.json()["metode_digunakan"] == "content_based_fallback"


def test_hybrid_returns_503_when_model_probabilities_have_wrong_shape(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    _patch_model(monkeypatch)
    monkeypatch.setattr(
        hybrid_service,
        "class_probabilities",
        lambda _model, matrix: np.ones((len(matrix), 3)) / 3,
    )

    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 503
    assert response.json()["detail"] == "Artefak model hybrid lokal tidak siap digunakan."


def test_hybrid_rejects_unknown_reference_id_before_loading_model(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)

    def should_not_load():
        pytest.fail("model tidak seharusnya dimuat untuk referensi yang tidak valid")

    monkeypatch.setattr(hybrid_service, "_load_saved_model", should_not_load)
    request = _payload()
    request["target_kalori_id"] = 999
    response = client.post("/api/v1/recommendations/hybrid", json=request)

    assert response.status_code == 400
    assert response.json()["detail"] == "ID target kalori tidak ditemukan."


def test_hybrid_rejects_inconsistent_allergy_payload_at_request_boundary(client):
    response = client.post(
        "/api/v1/recommendations/hybrid",
        json=_payload(status_alergi=False, alergen_ids=[1]),
    )

    assert response.status_code == 422


def test_hybrid_returns_single_remaining_recommendation(
    client, db_session, seed_referensi, monkeypatch
):
    _buat_menu(db_session, 301, "Menu Tunggal", 400, 20, 30, 10, "Sedang")
    _patch_model(monkeypatch)

    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 200
    assert response.json()["jumlah_kandidat"] == 1
    assert [item["nama_makanan"] for item in response.json()["kandidat"]] == ["Menu Tunggal"]


def test_hybrid_returns_two_remaining_recommendations(
    client, db_session, seed_referensi, monkeypatch
):
    _buat_menu(db_session, 302, "Menu Dua A", 400, 20, 30, 10, "Sedang")
    _buat_menu(db_session, 303, "Menu Dua B", 420, 22, 32, 11, "Sedang")
    _patch_model(monkeypatch)

    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 200
    body = response.json()
    assert body["jumlah_kandidat"] == 2
    assert len({item["id_makanan"] for item in body["kandidat"]}) == 2
    scores = [item["skor_hybrid"] for item in body["kandidat"]]
    assert scores == sorted(scores, reverse=True)


def test_hybrid_tie_breaks_by_food_id_and_removes_duplicate_candidates(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    _patch_model(monkeypatch)
    original_filter = hybrid_service.urutkan_katalog_kandidat

    def duplicate_first_food(db, request):
        candidates = original_filter(db, request)
        return candidates + [candidates[0]]

    monkeypatch.setattr(hybrid_service, "urutkan_katalog_kandidat", duplicate_first_food)
    monkeypatch.setattr(hybrid_service, "_hybrid_content_score", lambda _row, _priority: 50.0)

    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 200
    candidates = response.json()["kandidat"]
    ids = [item["id_makanan"] for item in candidates]
    scores = [item["skor_hybrid"] for item in candidates]
    # The constant CBF score and StubPipeline probabilities force an exact tie;
    # this assertion proves that the ID tie-break is actually exercised.
    assert len(scores) == 3
    assert len(set(scores)) == 1
    assert ids == [101, 102, 103]
    assert ids == sorted(ids)
    assert len(ids) == len(set(ids))


def test_hybrid_same_request_returns_same_order_and_scores(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    _patch_model(monkeypatch)

    first = client.post("/api/v1/recommendations/hybrid", json=_payload())
    second = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert first.status_code == second.status_code == 200
    first_body, second_body = first.json(), second.json()
    assert [item["id_makanan"] for item in first_body["kandidat"]] == [
        item["id_makanan"] for item in second_body["kandidat"]
    ]
    for first_item, second_item in zip(first_body["kandidat"], second_body["kandidat"]):
        for key in ("skor_content_based", "skor_ml", "skor_hybrid"):
            assert first_item[key] == pytest.approx(second_item[key], abs=1e-12)


def test_hybrid_internal_invalid_score_returns_500_not_client_error(
    client, db_session, seed_referensi, monkeypatch
):
    _seed_hybrid_foods(db_session)
    _patch_model(monkeypatch)
    monkeypatch.setattr(
        hybrid_service,
        "_hybrid_content_score",
        lambda _row, _priority: float("nan"),
    )

    response = client.post("/api/v1/recommendations/hybrid", json=_payload())

    assert response.status_code == 500
    assert response.json()["detail"] == "Perhitungan skor rekomendasi gagal."
