from uuid import uuid4

from sqlalchemy import inspect

from app.models.alergen import Alergen, KandunganAlergen
from app.models.makanan import InformasiGizi, Makanan


def test_cbf_ignores_legacy_session_header_and_history_routes_are_absent(client, db_session, seed_referensi):
    db_session.add(Alergen(id_alergen=901, nama_alergen="Uji alergi", kata_kunci="uji"))
    db_session.add(
        Makanan(
            id_makanan=901,
            nama_makanan="Menu stateless",
            deskripsi_porsi="1 porsi",
            sumber_data="test fixture",
            kelompok_kalori="Sedang",
            versi_dataset="test",
        )
    )
    db_session.add(
        InformasiGizi(
            id_makanan=901,
            kalori=400,
            karbohidrat=50,
            lemak=10,
            protein=20,
        )
    )
    db_session.flush()

    response = client.post(
        "/api/v1/recommendations/content-based",
        headers={"X-Session-ID": str(uuid4())},
        json={
            "target_kalori_id": 2,
            "prioritas_id": 1,
            "status_alergi": False,
            "alergen_ids": [],
        },
    )

    assert response.status_code == 200
    assert response.json()["jumlah_kandidat"] >= 0
    assert "/api/v1/recommendation-history" not in client.app.openapi()["paths"]
    assert client.get("/api/v1/recommendation-history").status_code == 404
    assert client.delete("/api/v1/recommendation-history").status_code == 404
    assert "X-Session-ID" not in str(client.app.openapi()["paths"]["/api/v1/recommendations/content-based"]["post"])
    assert "riwayat_rekomendasi" not in inspect(db_session.get_bind()).get_table_names()
