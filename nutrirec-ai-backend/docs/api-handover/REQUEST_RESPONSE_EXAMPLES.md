# Request and Response Examples

## Synthetic hybrid request

```http
POST /api/v1/recommendations/hybrid
X-API-Key: <provided separately>
Content-Type: application/json
```

```json
{"target_kalori_id":2,"prioritas_id":1,"status_alergi":false,"alergen_ids":[]}
```

## Sanitized actual Phase 17B response evidence

The initial live report observed HTTP 200, model `Random Forest:pd11-phase5-rf-exploratory-002`, dataset `food-v2-demo-PD11-R2`, method `hybrid`, fallback `false`, alpha `0.5`, and three candidates. Actual reported scores:

| Food ID/name | CBF | ML | Hybrid |
|---|---:|---:|---:|
| 10 — Ayam Bakar Taliwang | 100.0000000000 | 85.9883174901 | 92.9941587451 |
| 9 — Ayam Geprek | 85.3010625738 | 81.9280201046 | 83.6145413392 |
| 7 — Rawon Daging Sapi | 89.3742621015 | 71.5443719085 | 80.4593170050 |

Each reported hybrid value matched `0.5 * CBF + 0.5 * ML` in that run. This evidence does not resolve repeat-request consistency: the initial report recorded a failure and did not preserve per-call responses. The values above are test evidence, never constants to hardcode.

