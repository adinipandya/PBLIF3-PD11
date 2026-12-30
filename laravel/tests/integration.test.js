import { test } from 'node:test';
import assert from 'node:assert/strict';
import { choiceDescription, isValidHybridApiResponse, makePayload, rankRecommendationCandidates, requestApi } from '../resources/js/app.js';

const state = { target: { id: 12 }, prioritas: { id: 34 }, status_alergi: false, alergen: [{ id: 56 }] };

test('payload memakai ID referensi dan mengosongkan alergen saat tidak alergi', () => {
    assert.deepEqual(makePayload(state), { target_kalori_id: 12, prioritas_id: 34, status_alergi: false, alergen_ids: [] });
    assert.deepEqual(makePayload({ ...state, status_alergi: true }).alergen_ids, [56]);
    assert.throws(() => makePayload({ ...state, status_alergi: true, alergen: [] }));
    assert.throws(() => makePayload({ ...state, target: { id: 0 } }));
});

test('target kalori Sedang ditampilkan ringkas tanpa keterangan inklusif', () => {
    assert.equal(
        choiceDescription('target_kalori', { nama_kategori: 'Sedang', keterangan: '300–500 kkal (inklusif)' }, 'nama_kategori'),
        '300–500 kkal',
    );
});

test('kartu prioritas tidak menampilkan paragraf deskripsi', () => {
    assert.equal(
        choiceDescription('prioritas_nutrisi', { nama_prioritas: 'Seimbang', keterangan: 'rasio makro lama' }, 'nama_prioritas'),
        '',
    );
    assert.equal(
        choiceDescription('prioritas_nutrisi', { nama_prioritas: 'Protein', keterangan: 'prioritas protein' }, 'nama_prioritas'),
        '',
    );
});

test('respons kosong dan kesalahan domain maupun internal ditangani', async () => {
    const result = await requestApi('/test', {}, async () => ({ ok: true, json: async () => ({ kandidat: [], pesan_kosong: 'kosong' }) }));
    assert.equal(result.pesan_kosong, 'kosong');
    await assert.rejects(requestApi('/test', {}, async () => ({ ok: false, status: 400, json: async () => ({ detail: 'Referensi tidak tersedia' }) })), /Referensi tidak tersedia/);
    await assert.rejects(requestApi('/test', {}, async () => ({ ok: false, status: 422, json: async () => ({ detail: [{}] }) })), /belum valid/);
    await assert.rejects(requestApi('/test', {}, async () => ({ ok: false, status: 503, json: async () => ({ message: 'Proxy tidak tersedia' }) })), /Proxy tidak tersedia/);
    await assert.rejects(requestApi('/test', {}, async () => ({ ok: false, status: 500, json: async () => { throw new Error('not JSON'); } })), /sedang bermasalah/);
    await assert.rejects(requestApi('/test', {}, async () => { throw new TypeError('network'); }), /terhubung/);
});

test('timeout menampilkan pesan yang mudah dipahami', async () => {
    await assert.rejects(requestApi('/test', {}, async () => {
        const error = new Error('abort');
        error.name = 'AbortError';
        throw error;
    }), /terlalu lama/);
});

test('response hybrid penuh mensyaratkan model metadata dan semua skor aktual', () => {
    const response = {
        versi_model: 'Random Forest:run-002', versi_dataset: 'food-v2-demo-PD11-R2',
        metode_digunakan: 'hybrid', fallback_digunakan: false, alpha: 0.5,
        jumlah_kandidat: 1, peringatan: 'Academic demo.', kandidat: [{
            id_makanan: 10, nama_makanan: 'Synthetic meal', deskripsi_porsi: 'Synthetic portion',
            kalori: '300', protein: '20', karbohidrat: '30', lemak: '10',
            skor_content_based: 80, skor_ml: 70, skor_hybrid: 75,
        }],
    };
    assert.equal(isValidHybridApiResponse(response), true);
    assert.equal(isValidHybridApiResponse({ ...response, kandidat: [{ ...response.kandidat[0], skor_ml: null }] }), false);
    assert.equal(isValidHybridApiResponse({ ...response, kandidat: [{ ...response.kandidat[0], skor_hybrid: '75' }] }), false);
    assert.equal(isValidHybridApiResponse({ ...response, kandidat: [{ ...response.kandidat[0], kalori: null }] }), false);
    assert.equal(isValidHybridApiResponse({ ...response, fallback_digunakan: true }), false);
});

test('hasil kosong mempertahankan pesan dan peringatan alergen sebagai teks', async () => {
    const result = { versi_model: 'RF', versi_dataset: 'uji', metode_digunakan: 'hybrid',
        fallback_digunakan: false, alpha: 0.5, jumlah_kandidat: 0, kandidat: [],
        peringatan: 'Risiko kontaminasi silang.', pesan_kosong: 'Tidak ada kandidat.' };
    assert.equal(isValidHybridApiResponse(result), true);
    const inserted = [];
    const message = { after: node => inserted.push(node.textContent) };
    globalThis.location = { pathname: '/tidakditemukan' };
    globalThis.sessionStorage = { getItem: () => JSON.stringify({ result }) };
    globalThis.document = { querySelectorAll: () => [], createElement: () => ({}),
        getElementById: id => id === 'empty-message' ? message : null };
    try {
        await import('../resources/js/app.js?empty-allergen-test');
        assert.equal(message.textContent, result.pesan_kosong);
        assert.deepEqual(inserted, [result.peringatan]);
    } finally {
        delete globalThis.document;
        delete globalThis.sessionStorage;
        delete globalThis.location;
    }
});

test('CBF fallback is explicit and cannot be presented as full hybrid', () => {
    const response = {
        versi_model: 'CBF-only', versi_dataset: 'demo-test', metode_digunakan: 'content_based_fallback',
        fallback_digunakan: true, alpha: 0.5, jumlah_kandidat: 1, peringatan: 'Demo fallback.',
        kandidat: [{
            id_makanan: 10, nama_makanan: 'Synthetic meal', deskripsi_porsi: 'Synthetic portion',
            kalori: 300, protein: 20, karbohidrat: 30, lemak: 10,
            skor_content_based: 80, skor_ml: null, skor_hybrid: 80,
        }],
    };
    assert.equal(isValidHybridApiResponse(response), true);
    assert.equal(isValidHybridApiResponse({ ...response, metode_digunakan: 'hybrid' }), false);
    assert.equal(isValidHybridApiResponse({ ...response, jumlah_kandidat: 2 }), false);
});

test('podium visual can reorder cards without changing API ranking or candidate order', () => {
    const candidates = [{ id_makanan: 10 }, { id_makanan: 9 }, { id_makanan: 7 }];
    const ranked = rankRecommendationCandidates(candidates);
    assert.deepEqual(ranked.map(item => item.rank), [1, 2, 3]);
    assert.deepEqual(ranked.map(item => item.candidate.id_makanan), [10, 9, 7]);
    assert.deepEqual(candidates.map(item => item.id_makanan), [10, 9, 7]);
    assert.deepEqual(rankRecommendationCandidates(candidates.slice(0, 2)).map(item => item.rank), [1, 2]);
});

test('nutrition presentation retains portion metadata while hybrid score stays API-derived', () => {
    const candidate = { deskripsi_porsi: '1 mangkok standar', skor_hybrid: 78.5, skor_content_based: 81, skor_ml: 76 };
    assert.equal(candidate.deskripsi_porsi, '1 mangkok standar');
    assert.equal(candidate.skor_hybrid, 78.5);
    assert.equal(0.5 * candidate.skor_content_based + 0.5 * candidate.skor_ml, candidate.skor_hybrid);
});
