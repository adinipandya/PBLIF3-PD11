# NutriRec AI API handover (CBF active / hybrid local validation)

## Environments

- Active CBF API: `https://nutrirec-ai-backend-production.up.railway.app`
- Hybrid API: **locally validated only; not deployed; no URL assigned**.
- OpenAPI: `<base-url>/openapi.json`; Swagger UI: `<base-url>/docs`.

All protected routes require `X-API-Key`. Keep the key in a server-side secret
store (for example Laravel `.env`); never send it to browser JavaScript, source
control, Postman shared environments, or logs. Laravel should proxy requests
server-to-server.

## Routes

`GET /health` reports process status; `GET /ready` reports database readiness.
Authenticated routes include `GET /api/v1/reference-data`,
`GET /api/v1/foods`, `POST /api/v1/recommendations/content-based`, and
`POST /api/v1/recommendations/hybrid`.

Use IDs from `reference-data`; do not hard-code IDs. Request body:

```json
{
  "target_kalori_id": 2,
  "prioritas_id": 1,
  "status_alergi": false,
  "alergen_ids": []
}
```

When `status_alergi` is true, `alergen_ids` must contain one or more unique
IDs. When false, it must be empty. Known catalog allergen filtering remains a
deterministic safety gate; catalog data is not a medical safety guarantee.

## Hybrid response interpretation

The response carries `versi_model`, `versi_dataset`, `metode_digunakan`,
`fallback_digunakan`, `alpha`, `kandidat`, and `peringatan`. Candidates expose
`skor_content_based`, `skor_ml`, and `skor_hybrid`.

The current formula is `hybrid = 0.5 * CBF + 0.5 * ML`, with scores on 0–100.
CBF-only fallback is explicitly marked `metode_digunakan=content_based_fallback`,
`fallback_digunakan=true`, and `skor_ml=null`; it must not be described as
Random Forest inference. A future hybrid deployment must report
`metode_digunakan=hybrid` and `fallback_digunakan=false` only when the model
actually produced the ML score. The RF remains an exploratory academic
candidate, not a production or clinical nutrition model.

## Errors

- `401`: missing/invalid API key.
- `422`: invalid request schema or inconsistent allergy IDs.
- `400`: unknown reference IDs.
- `503`: database not ready or required model artifact unavailable.
- `500`: inference/scoring failure; response does not expose internal details.

## Laravel server-side example

```php
$response = Http::acceptJson()
    ->withHeader('X-API-Key', config('services.nutrirec_ai.access_token'))
    ->connectTimeout(5)->timeout(30)
    ->post(rtrim(config('services.nutrirec_ai.base_url'), '/') . '/api/v1/recommendations/hybrid', $payload);
```

Do not put `X-API-Key` in a Blade template or frontend bundle. Consult the
live OpenAPI document for the exact deployed response schemas; this guide does
not claim the future hybrid service is deployed.

## Phase 16 local validation evidence

The following is an actual response from the isolated local Docker + MySQL
demonstration test. It is not a response from Railway and does not establish
clinical, nutritional, or production validity.

```json
{
  "mode": "hybrid_eksploratif",
  "versi_model": "Random Forest:pd11-phase5-rf-exploratory-002",
  "versi_dataset": "food-v2-demo-PD11-R2",
  "metode_digunakan": "hybrid",
  "fallback_digunakan": false,
  "alpha": 0.5,
  "jumlah_kandidat": 3,
  "kandidat": [
    {
      "id_makanan": 10,
      "nama_makanan": "Ayam Bakar Taliwang",
      "deskripsi_porsi": "1 potong (paha/dada besar) (tanpa nasi)",
      "berat_porsi_gram": null,
      "kalori": "342.00",
      "protein": "27.00",
      "karbohidrat": "4.00",
      "lemak": "22.00",
      "skor_content_based": 100,
      "skor_ml": 85.98831749011389,
      "skor_hybrid": 92.99415874505695
    },
    {
      "id_makanan": 9,
      "nama_makanan": "Ayam Geprek",
      "deskripsi_porsi": "1 potong dada + sambal (tanpa nasi)",
      "berat_porsi_gram": null,
      "kalori": "450.00",
      "protein": "30.00",
      "karbohidrat": "15.00",
      "lemak": "30.00",
      "skor_content_based": 85.30106257378985,
      "skor_ml": 81.92802010459855,
      "skor_hybrid": 83.6145413391942
    },
    {
      "id_makanan": 7,
      "nama_makanan": "Rawon Daging Sapi",
      "deskripsi_porsi": "1 mangkuk (daging + kuah + tauge)",
      "berat_porsi_gram": null,
      "kalori": "320.00",
      "protein": "22.00",
      "karbohidrat": "10.00",
      "lemak": "20.00",
      "skor_content_based": 89.37426210153482,
      "skor_ml": 71.54437190852474,
      "skor_hybrid": 80.45931700502979
    }
  ],
  "pesan_kosong": null,
  "peringatan": "Hybrid memakai artefak ML eksploratif, bukan model produksi; skor bukan probabilitas, saran medis, atau jaminan keamanan alergi. MODE DEMO: menu dengan alergen tercatat yang belum diverifikasi dapat tampil; filter hanya mencocokkan daftar tercatat dan hasil bukan pernyataan bebas alergen atau aman dikonsumsi."
}
```

Manual arithmetic for the first candidate: `0.5 * 100 + 0.5 * 85.98831749011389
= 92.99415874505695`. The candidates are ordered by descending hybrid score.
The tested response used `fallback_digunakan=false`; allergen-filter testing
separately confirmed matching foods were excluded before scoring.

## Distribution scope recorded for this package

The project owner has explicitly confirmed that the authorized party approved
Railway hosting of the run-002 model and the 20-food research catalog for an
academic demonstration. The release scope excludes raw survey responses,
respondent identities, training splits/folds, notebooks, predictions, and
other private research artifacts. No separate approval document, approver
identity, or approval date was supplied to this handover, and none is
invented. The source research manifest is retained unchanged as provenance;
this scope-specific confirmation does not authorize clinical or general
production use. See `PHASE15B_RUNTIME_ALLOWLIST.md` for the release allowlist.
