# Phase 16 local hybrid validation report

## Scope

Validation used the isolated clean deployment directory and a disposable local
MySQL 8.4 container on a private Docker network. No Railway service was
changed, no image was pushed, and no production database was used. The runtime
bundle contained the explicitly permitted run-002 model and 20-food catalog;
it contained no Git history, active `.env`, database file, survey/experiment
tree, CSV/Parquet dataset, notebook, or Laravel frontend.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| Docker build from clean directory | PASSED | `nutrirec-ai:hybrid-phase16-local` built from `Dockerfile.hybrid` |
| MySQL 8.4 connection and Alembic | PASSED | Fresh isolated database migrated through revisions 0001–0005 |
| Empty-database catalog initialization | PASSED | Importer validated 20 foods, 0 errors, inserted 20 foods and 52 allergen relations |
| Health/readiness/docs/OpenAPI | PASSED | `/health`, `/ready`, `/docs`, `/openapi.json` returned 200 |
| API authentication | PASSED | Protected request without key returned 401; token value was not logged |
| Reference data and food listing | PASSED | Authenticated routes returned 200 |
| CBF recommendation | PASSED | Authenticated request returned 200 |
| Run-002 hybrid inference, fallback disabled | PASSED | HTTP 200; `metode_digunakan=hybrid`, `fallback_digunakan=false`, alpha 0.5, ML scores non-null |
| Ranking and arithmetic | PASSED | Candidates descending by hybrid score; first score recomputed as `0.5*100 + 0.5*85.98831749011389 = 92.99415874505695` |
| Allergen exclusion | PASSED | Request with the catalog's egg reference returned candidates excluding foods with the matching recorded relation |
| Invalid allergy schema | PASSED | Inconsistent allergy fields returned 422 |
| Explicit CBF fallback behavior | PASSED | Separate fallback-enabled check returned `content_based_fallback`, `fallback_digunakan=true`, `skor_ml=null` |
| Required model missing | PASSED | Fallback-disabled entrypoint exited nonzero |
| Model checksum mismatch | PASSED | Disposable tampered copy failed startup validation; source bundle was unchanged |
| Container restart | PASSED | Readiness returned 200 after restart; observed poll-to-ready time 38 ms |
| Idle memory / image size | MEASURED | Container RSS 152.9 MiB at idle; image 837,645,440 bytes (~799 MiB) |

The readiness interval is a local post-restart observation, not a cold-start
benchmark. CPU peak/load, Railway resource behavior, live Laravel E2E, and
production availability were not measured. Runtime catalog seeding only runs
when the food table is empty; it does not replace a populated catalog.

## Actual hybrid response

See `API_HANDOVER_HYBRID.md` for the exact local JSON response and per-candidate
score calculation. The response is not from Railway and the research model is
not a clinically validated or production recommendation model.

## Privacy and release boundary

The clean build included only the allowlisted runtime, exact model bundle, and
20-food catalog. A path scan of the image found zero survey/experiment paths,
CSV/database files, or notebooks. Distribution authorization is limited to
the academic demonstration scope recorded in `PHASE16_DISTRIBUTION_AUTHORIZATION.md`.
