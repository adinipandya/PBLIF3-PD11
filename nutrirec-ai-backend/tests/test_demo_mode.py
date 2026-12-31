from types import SimpleNamespace

import numpy as np

from app.services import hybrid_service, makanan_service
from app.models.makanan import Makanan
from tests.test_recommendations import _buat_menu


class DemoPipeline:
    named_steps = {"model": SimpleNamespace(classes_=np.array([1, 2, 3, 4]))}

    def predict(self, matrix):
        return np.full(len(matrix), 3)

    def predict_proba(self, matrix):
        return np.tile([0.0, 0.0, 1.0, 0.0], (len(matrix), 1))


def seed_unverified_demo_foods(db):
    for food_id, calories in zip((701, 702, 703, 704), (350, 400, 450, 480)):
        _buat_menu(
            db,
            food_id,
            f"Demo Menu {food_id}",
            calories,
            20,
            30,
            10,
            "Sedang",
            allergen_ids=[2],
            status="Belum diverifikasi",
        )


def test_demo_can_rank_unverified_catalog_but_still_excludes_selected_allergen(
    client, db_session, seed_referensi, monkeypatch
):
    seed_unverified_demo_foods(db_session)
    monkeypatch.setattr(
        makanan_service,
        "get_settings",
        lambda: SimpleNamespace(APP_ENV="demo", DEMO_MODE=True),
    )
    monkeypatch.setattr(
        hybrid_service,
        "_load_saved_model",
        lambda: ({"source_run_id": "demo-test"}, DemoPipeline()),
    )
    monkeypatch.setattr(
        "app.api.v1.hybrid.get_settings",
        lambda: SimpleNamespace(APP_ENV="demo", DEMO_MODE=True),
    )

    no_selected_allergen = client.post(
        "/api/v1/recommendations/hybrid",
        json={"target_kalori_id": 2, "prioritas_id": 1, "status_alergi": False, "alergen_ids": []},
    )
    assert no_selected_allergen.status_code == 200
    assert no_selected_allergen.json()["jumlah_kandidat"] == 3
    assert "MODE DEMO" in no_selected_allergen.json()["peringatan"]
    assert "belum diverifikasi oleh pihak kompeten" in no_selected_allergen.json()["peringatan"]
    assert "kontaminasi silang" in no_selected_allergen.json()["peringatan"]

    selected_recorded_allergen = client.post(
        "/api/v1/recommendations/hybrid",
        json={"target_kalori_id": 2, "prioritas_id": 1, "status_alergi": True, "alergen_ids": [2]},
    )
    assert selected_recorded_allergen.status_code == 200
    assert selected_recorded_allergen.json()["jumlah_kandidat"] == 0


def test_normal_mode_continues_to_reject_unverified_allergen_rows(
    db_session, seed_referensi, monkeypatch
):
    _buat_menu(
        db_session,
        710,
        "Menu Belum Terverifikasi",
        400,
        20,
        30,
        10,
        "Sedang",
        allergen_ids=[2],
        status="Belum diverifikasi",
    )
    monkeypatch.setattr(
        makanan_service,
        "get_settings",
        lambda: SimpleNamespace(APP_ENV="production", DEMO_MODE=False),
    )
    food = db_session.get(Makanan, 710)
    assert not makanan_service._lolos_alergi(food, set())


def test_demo_environment_requires_api_key(monkeypatch):
    from app.core import security
    from fastapi import HTTPException

    token = "demo-only-token-long-enough-1234567890"
    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: SimpleNamespace(APP_ENV="demo", API_ACCESS_TOKEN=token),
    )
    try:
        security.require_api_access(None)
    except HTTPException as error:
        assert error.status_code == 401
    else:
        raise AssertionError("Mode demo harus mewajibkan X-API-Key")
    assert security.require_api_access(token) is None


def test_demo_cbf_response_warns_about_unverified_allergen_records(
    client, db_session, seed_referensi, monkeypatch
):
    seed_unverified_demo_foods(db_session)
    monkeypatch.setattr(
        makanan_service,
        "get_settings",
        lambda: SimpleNamespace(APP_ENV="demo", DEMO_MODE=True),
    )
    monkeypatch.setattr(
        "app.api.v1.rekomendasi.get_settings",
        lambda: SimpleNamespace(APP_ENV="demo", DEMO_MODE=True),
    )

    response = client.post(
        "/api/v1/recommendations/content-based",
        json={"target_kalori_id": 2, "prioritas_id": 1, "status_alergi": False, "alergen_ids": []},
    )

    assert response.status_code == 200
    assert "MODE DEMO" in response.json()["peringatan"]
    assert "belum diverifikasi" in response.json()["peringatan"]
