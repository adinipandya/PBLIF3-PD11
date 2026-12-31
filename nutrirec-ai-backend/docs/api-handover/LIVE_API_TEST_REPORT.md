# Live API Test Report

## Persiapan Handover — audit OpenAPI GET, 30 Desember 2026

Lima GET publik `/docs`, `/redoc`, `/openapi.json`, `/health` dan `/ready` mengembalikan 200. Delapan path dan schema request/response live dibandingkan dengan source dan snapshot. Kontrak sama, kecuali `additionalProperties: true` hanya tercantum pada schema response statistics production. Field body, header `X-API-Key`, required/optional dan positive integer sesuai. Tidak ada protected request positif yang dikirim ulang dalam audit dokumentasi ini. Hasil request production di bawah adalah bukti Phase 20D, bukan run baru.

## Phase 20D — 30 Desember 2026, PASS

Railway `nutrirec-ai-hybrid-api`, deployment `cc419d28-7419-4351-afa8-13de6ecc7085`. `/health`, `/ready` (database connected), `/docs`, `/openapi.json`, referensi, daftar, detail, statistik, CBF dan Hybrid HTTP 200. OpenAPI live identik secara JSON dengan snapshot. Tanpa kunci dan kunci salah: 401. Payload kosong: 422. Newman 6.2.3: 22 permintaan sintetis, 46 asersi, 0 kegagalan. Tidak mengirim `X-Session-ID`.

Target 2, prioritas 1, tanpa alergi: lima respons Hybrid memakai Random Forest run 002, dataset `food-v2-demo-PD11-R2`, alpha 0,5, tanpa fallback. Skor ML tersedia; skor Hybrid sesuai rata-rata CBF dan ML. Urutan ID 10, 9, 7; skor 92,99 / 83,61 / 80,46. Selisih skor antarpermintaan dalam toleransi absolut 1e-8. Profil [1] dan [1,2] menghasilkan kandidat kosong pada kedua metode. Ada 52 metadata sumber pada 20 makanan, bukan persetujuan klinis.

## Riwayat Phase 17B

Initial Phase 17B live report: `2026-12-20T15:31:26Z`; sanitized evidence is recorded in the repository's Phase 17B reports.

Initial checks reported PASS for reference data, catalogue (20 records), CBF, run-002 hybrid metadata, score formula, Phase 16 rounded benchmark comparison, recorded-allergen single/multiple scenarios, negative request cases, and missing-key rejection. Initial repeated-request consistency was FAIL. Its report did not contain individual response snapshots, so root cause was not established. The initial tie-break PASS was invalidated because no equal-score pair was observed; status is NOT OBSERVED.

Detailed retest (2026-12-20T23:23:57Z) completed: three identical synthetic hybrid requests returned HTTP 200. Candidate IDs/order, metadata, and non-score fields matched exactly. Maximum corresponding score delta was `1.4210854715202004e-14`, under the unchanged `1e-6` tolerance. Exact response identity remains FAIL; semantic consistency is PASS. The exact-identity failure is non-blocking because only insignificant floating-point score precision differed and the contract does not require bitwise numeric identity. Equal-score tie-break was NOT OBSERVED live; a local backend regression test forces exact ties and confirms ascending ID order.

The live evidence confirms run-002 model metadata, `food-v2-demo-PD11-R2`, `metode_digunakan=hybrid`, `fallback_digunakan=false`, and alpha `0.5`. Live model-unavailable/empty-catalog/checksum-mismatch fault injection was not performed. No clinical or comprehensive allergen-safety claim is made.

