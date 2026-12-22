# API Endpoint Reference

Base URL: `https://nutrirec-ai-hybrid-api-production.up.railway.app`  
Authentication for protected routes: `X-API-Key: <provided separately>`.

| Method | Path | Auth | Use |
|---|---|---|---|
| GET | `/health` | No | Process-level health only; does not prove DB/model readiness. |
| GET | `/ready` | No | Database readiness check. |
| GET | `/api/v1/reference-data` | Yes | Target calories, nutrient priorities, allergens. |
| GET | `/api/v1/foods` | Yes | Food catalogue with nutrition and recorded allergen relations. |
| GET | `/api/v1/foods/{id_makanan}` | Yes | One catalogue item. |
| GET | `/api/v1/foods/statistics` | Yes | Catalogue-quality summary. |
| POST | `/api/v1/recommendations/content-based` | Yes | Prototype CBF baseline; stateless recommendation response. |
| POST | `/api/v1/recommendations/hybrid` | Yes | Primary endpoint for the final academic demo. |

Recommendation request body:

```json
{"target_kalori_id":2,"prioritas_id":1,"status_alergi":false,"alergen_ids":[]}
```

Hybrid response contains `versi_model`, `versi_dataset`, `metode_digunakan`, `fallback_digunakan`, `alpha`, `jumlah_kandidat`, `kandidat`, `pesan_kosong`, and `peringatan`. Each candidate contains food identity, portion, nutrition, `skor_content_based`, nullable `skor_ml`, and `skor_hybrid`.

The live OpenAPI file is included as `openapi.json`; use it as the source of field-level contract. The current live OpenAPI describes Decimal nutrition values as strings and scores as numbers.

# Contract/version note

The checked-in `openapi.json` is a snapshot whose descriptive text refers to catalogue revision R1. It is not the live contract for the current demo dataset: authenticated live API evidence reports `food-v2-demo-PD11-R2`. Keep this discrepancy explicit; do not edit the historical snapshot to imply it was freshly generated from the R2 deployment. The deployment's current `/openapi.json` is authoritative for its HTTP schema, while `versi_dataset` in API responses identifies the served catalogue version.

