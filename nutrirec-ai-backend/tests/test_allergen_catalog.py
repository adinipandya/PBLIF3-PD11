import csv
from types import SimpleNamespace

import pytest
from sqlalchemy import text

from app.core.allergen_review import RISIKO_TERBUKA
from app.models import Alergen, KandunganAlergen, Makanan
from app.services import hybrid_service, makanan_service
from scripts import import_dataset as importer
from scripts.demo_content_based import ALERGEN_IDS, run
from tests.test_recommendations import _buat_menu, _bukti_uji


def test_catalog_import_and_review_union(db_session, monkeypatch, artifact_root, food_csv):
    from sqlalchemy.orm import Session
    db_session.add_all(Alergen(id_alergen=i, nama_alergen=n, kata_kunci=n.lower())
                       for n, i in ALERGEN_IDS.items())
    db_session.flush()
    monkeypatch.setattr(importer, 'SessionLocal', lambda: Session(bind=db_session.connection()))
    importer.jalankan_impor(str(food_csv))
    links = db_session.query(KandunganAlergen).all()
    pairs = {(r.id_makanan, r.id_alergen) for r in links}
    assert db_session.query(Makanan).count() == 20
    assert not db_session.execute(text('PRAGMA foreign_key_check')).all()
    assert all(r.status_verifikasi == 'Belum diverifikasi' and 'DatasetMakanan.csv' in r.catatan_verifikasi for r in links)
    with food_csv.open(encoding='utf-8-sig') as stream:
        rows = list(csv.DictReader(stream))
    assert all(r['STATUS ALERGEN'] == 'Belum diverifikasi' for r in rows)
    assert db_session.query(KandunganAlergen).filter_by(status_verifikasi='Terverifikasi').count() == 0
    assert {i for i in range(1, 21)} - {i for i, _ in pairs} == {16}
    assert pairs == {(int(r['NO']), ALERGEN_IDS[token.strip().capitalize()]) for r in rows
                     for token in r['ALERGEN TERCATAT'].split(';') if token != 'Tidak teridentifikasi'}
    workbook = artifact_root / 'data/Dataset_makanan.xlsx'
    excel = {(int(r['A']), ALERGEN_IDS[n]) for r in importer.baca_dataset(str(workbook))
             for n in importer.parse_alergen_tercatat(r['M'])}
    assert excel - pairs == {(i, a) for i, ids in RISIKO_TERBUKA.items() for a in ids}
    assert not pairs - excel
    with (artifact_root / 'nutrirec-ai-backend/docs/ALLERGEN_REVIEW_SHEET.csv').open(encoding='utf-8-sig') as stream:
        sheet = list(csv.DictReader(stream))
    assert len(sheet) == len(excel)
    assert {(int(r['food_id']), int(r['allergen_id'])) for r in sheet} == excel
    assert all(r['allergen_name'] in ALERGEN_IDS and ALERGEN_IDS[r['allergen_name']] == int(r['allergen_id'])
               and r['food_name'] == db_session.get(Makanan, int(r['food_id'])).nama_makanan for r in sheet)


def test_duplicates_spacing_and_ambiguous_names():
    assert importer.parse_alergen_tercatat('Telur; TELUR; daging  SAPI; Udang / seafood') == [
        'Telur', 'Daging sapi', 'Udang/seafood']
    for label in ('gluten', 'susu', 'seafood', 'kacang tanah'):
        with pytest.raises(ValueError, match='tidak dikenali'):
            importer.parse_alergen_tercatat(label)


@pytest.mark.parametrize('endpoint', ['content-based', 'hybrid'])
@pytest.mark.parametrize('selected', [[1], [1, 3]])
def test_demo_unknown_and_partial_evidence_fail_before_ranking(
    client, db_session, seed_referensi, monkeypatch, endpoint, selected
):
    demo = SimpleNamespace(APP_ENV='demo', DEMO_MODE=True)
    monkeypatch.setattr(makanan_service, 'get_settings', lambda: demo)
    from app.core import security
    monkeypatch.setattr(security, 'get_settings', lambda: SimpleNamespace(APP_ENV='development', API_ACCESS_TOKEN=None))
    for i, status in enumerate(['Belum diverifikasi', 'Terverifikasi', 'Terverifikasi'], 101):
        _buat_menu(db_session, i, f'Menu {i}', 400, 20, 40, 10, 'Sedang', [2], status)
    db_session.get(KandunganAlergen, (102, 2)).catatan_verifikasi = _bukti_uji([3])['catatan_verifikasi']
    db_session.get(KandunganAlergen, (103, 2)).id_pengelola = None
    db_session.flush()
    def forbidden(*args, **kwargs):
        pytest.fail('Kandidat tidak layak mencapai scoring, ML atau fallback')
    monkeypatch.setattr(makanan_service, 'hitung_skor_katalog', forbidden)
    monkeypatch.setattr(hybrid_service, '_cbf_fallback_result', forbidden)
    monkeypatch.setattr(hybrid_service, '_load_saved_model', forbidden)
    response = client.post('/api/v1/recommendations/' + endpoint, json={
        'status_alergi': True, 'alergen_ids': selected, 'target_kalori_id': 2, 'prioritas_id': 1})
    assert response.status_code == 200
    body = response.json()
    assert body['kandidat'] == [] and body['jumlah_kandidat'] == 0
    assert 'batasan alergen' in body['pesan_kosong'] and 'kontaminasi silang' in body['peringatan']
    assert client.get('/api/v1/foods/103').json()['alergen'][0]['status_verifikasi'] == 'Belum diverifikasi'
    assert client.get('/api/v1/foods/statistics').json()['data_alergen']['status_verifikasi']['Belum diverifikasi'] == 2


def test_foods_api_exposes_owner_review_without_expert_claim(client, db_session, seed_referensi, monkeypatch):
    from app.core import security
    monkeypatch.setattr(security, 'get_settings', lambda: SimpleNamespace(APP_ENV='development', API_ACCESS_TOKEN=None))
    _buat_menu(db_session, 201, 'Owner checked', 400, 20, 40, 10, 'Sedang', [2], 'Diperiksa pengelola')
    food = db_session.get(Makanan, 201)
    relation = food.kandungan_alergen[0]
    relation.id_pengelola = 'owner-test'
    relation.waktu_verifikasi = __import__('datetime').datetime(2025, 1, 2, 12, 0)
    relation.bahan_penyebab = 'kedelai'
    relation.sumber_bukti = 'https://example.test/ingredients'
    relation.catatan_verifikasi = '{"ruang_lingkup":"pengelola","review_scope":"pengelola","keputusan":"Diperiksa pengelola","versi_dataset":"fix-PD11-R1","reviewer_id":"owner-test","bukti_komposisi":"catatan uji","sumber_id":"source-1","akses_tanggal":"2025-01-02","reviewed_at":"2025-01-02T12:00:00","bahan_ditinjau":[1,2],"id_dinyatakan_tidak_ada":[],"bahan_tidak_ada_ditinjau":[],"konflik_selesai":true,"kontaminasi_silang_ditinjau":true,"status_kontaminasi":"Belum diketahui"}'
    db_session.flush()
    response = client.get('/api/v1/foods/201')
    assert response.status_code == 200
    assert response.json()['alergen'][0]['status_verifikasi'] == 'Diperiksa pengelola'
    assert response.json()['alergen'][0]['status_sumber'] is None
    import json
    assert makanan_service._lolos_alergi(food, set())
    assert not makanan_service._lolos_alergi(food, {1})
    proof = json.loads(relation.catatan_verifikasi)
    proof.update(id_dinyatakan_tidak_ada=[1], bahan_tidak_ada_ditinjau=[1])
    relation.catatan_verifikasi = json.dumps(proof)
    assert not makanan_service._lolos_alergi(food, {1})
    proof['status_kontaminasi'] = 'Risiko terkendali'
    relation.catatan_verifikasi = json.dumps(proof)
    assert makanan_service._lolos_alergi(food, {1})
    assert not makanan_service._lolos_alergi(food, {2})
    relation.status_verifikasi = 'Perlu pemeriksaan lanjutan'
    db_session.flush()
    assert client.get('/api/v1/foods/201').json()['alergen'][0]['status_verifikasi'] == relation.status_verifikasi
    assert client.get('/api/v1/foods/statistics').json()['data_alergen']['status_verifikasi'][relation.status_verifikasi] == 1


@pytest.mark.parametrize('method', ['content-based', 'hybrid'])
def test_empty_catalog_and_recorded_conflict_have_distinct_messages(client, db_session, seed_referensi, method):
    url = '/api/v1/recommendations/' + method
    body = dict(status_alergi=True, alergen_ids=[1], target_kalori_id=2, prioritas_id=1)
    assert 'belum tersedia' in client.post(url, json=body).json()['pesan_kosong']
    _buat_menu(db_session, 201, 'Uji', 400, 20, 40, 10, 'Sedang', [1], 'Belum diverifikasi')
    assert 'mengandung alergen pilihan' in client.post(url, json=body).json()['pesan_kosong']


def test_unresolved_excel_risk_and_unknown_status_block_demo():
    item = KandunganAlergen(id_makanan=9, id_alergen=5, status_verifikasi='Terverifikasi',
                            bahan_penyebab='fixture', **_bukti_uji([1]))
    food = SimpleNamespace(id_makanan=9, versi_dataset='fix-PD11-R1', kandungan_alergen=[item])
    assert not makanan_service._lolos_alergi(food, {1}, allow_unverified_demo=True)
    item.status_verifikasi = 'tidak diketahui'
    assert not makanan_service._lolos_alergi(food, set(), allow_unverified_demo=True)


def test_offline_csv_with_unverified_ingredients(monkeypatch, food_csv):
    monkeypatch.setattr(makanan_service, 'get_settings', lambda: SimpleNamespace(APP_ENV='demo', DEMO_MODE=True))
    result = run(food_csv, 'Sedang', 'Protein', 'memiliki', [1])
    assert result['rekomendasi'] == [] and 'kontaminasi silang' in result['peringatan']
    assert result['ringkasan']['jumlah_makanan_sumber'] == 20


def test_offline_ml_skips_inference_when_allergen_filter_is_empty(monkeypatch, food_csv):
    from scripts import demo_ml_exploratory as demo
    monkeypatch.setattr(demo, '_load_model_context', lambda *args: pytest.fail('inference must be skipped'))
    result = demo.infer_hybrid('unused', food_csv, 'Random Forest',
                               'Sedang', 'Protein', 'memiliki', [1], 0.5)
    assert result['status'] == 'kosong' and result['rekomendasi_demo'] == []
    assert result['jumlah_kandidat_setelah_filter_alergi'] == 0


def test_demo_without_allergy_uses_shared_ranking(monkeypatch, food_csv):
    monkeypatch.setattr(makanan_service, 'get_settings', lambda: SimpleNamespace(APP_ENV='demo', DEMO_MODE=True))
    result = run(food_csv, 'Sedang', 'Protein', 'tidak', [])
    assert len(result['rekomendasi']) == 3
    assert result['ringkasan']['jumlah_kandidat_sebelum_top3'] == 18
    assert 'belum diverifikasi' in result['peringatan']


@pytest.mark.parametrize('key,value', [('status_kontaminasi', 'Tidak diketahui'),
    ('akses_tanggal', '9999-12-31'), ('bahan_ditinjau', [[1]]), ('keputusan', 'Ditolak'),
    ('bukti_persetujuan', ''), ('versi_dataset', 'lama')])
def test_invalid_category_evidence_fails_closed(key, value):
    import json
    metadata = _bukti_uji([1])
    payload = json.loads(metadata['catatan_verifikasi'])
    payload[key] = value
    metadata['catatan_verifikasi'] = json.dumps(payload)
    item = KandunganAlergen(id_makanan=101, id_alergen=2, status_verifikasi='Terverifikasi',
                            bahan_penyebab='fixture', **metadata)
    food = SimpleNamespace(id_makanan=101, versi_dataset='fix-PD11-R1', kandungan_alergen=[item])
    assert not makanan_service._lolos_alergi(food, {1}, allow_unverified_demo=True)
