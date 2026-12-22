# Deployment Guide — NutriRec AI Demo

## Status and scope

This is a deployment preparation guide, not evidence of a current Docker validation or production/medical service. The public image candidate is CBF-only; local research can still opt into Hybrid CBF/RF (alpha 0.5). Catalog allergen records remain unverified, and recommendations are not medical advice or a guarantee of allergen safety.

**External deployment is currently blocked.** The run-002 model manifest still has `do_not_commit_or_upload=true`; the image therefore excludes all model artifacts. The active catalog is also excluded until its distribution permission is resolved. The entrypoint refuses to seed an empty database when no authorized catalog is available. Do not upload the source/image or run Railway deployment until the exact package, catalog source, and provisioning process are approved.

`nutrirec-ai-backend/Dockerfile` and `Dockerfile.cbf-only` are CBF-only candidates. They set explicit fallback configuration, but no Docker build, smoke test, or deployment was performed during this remediation.

## Historical Phase 10 validation (not revalidated here)

The historical audit recorded Docker builds and smoke tests against a different bundle that included a catalog/model. Those results do not validate the current hardened configuration. No Docker build or container smoke test was run during this remediation.

## Railway configuration (after approvals only)

Project `nutrirec-ai`, service `nutrirec-ai-backend`, environment `production`:

| Variable/setting | Demo value |
|---|---|
| Builder / Dockerfile | Dockerfile / `nutrirec-ai-backend/Dockerfile` (CBF-only candidate) |
| Build context / root | `/` |
| Volume | `/data` |
| Healthcheck | `/ready`, timeout `300` seconds |
| `APP_ENV` | `demo` |
| `DEMO_MODE` | `true` |
| `DEBUG` | `false` |
| `DATABASE_URL` | `sqlite:////data/nutrirec-demo.db` |
| `DATASET_VERSION` | `food-v2-demo-PD11-R2` |
| `HYBRID_MODEL_PROFILE` | `phase5_run_002` to select the absent private profile and trigger explicit CBF fallback |
| `HYBRID_CBF_FALLBACK` | `true` for the CBF-only candidate |
| `API_ACCESS_TOKEN` | fresh secret, at least 32 chars, set in Railway Variables only |
| `ALLOWED_ORIGINS` | exact approved Laravel origin(s) |
| `PORT` | Railway-provided; do not hard-code |

No Railway variables/service were changed and no Railway command was run. The image does not include a catalog; an empty database will fail closed until a permitted catalog is provisioned. Do not deploy until catalog distribution, source upload policy, API token/origins, and database provisioning are approved. Never deploy from the main group repository containing research data.

The default deployment candidate is CBF-only. Local hybrid research remains available when private artifacts exist locally and an explicit local profile is selected; do not include those artifacts in an image or source upload.

## Runtime behavior

`scripts/deploy_entrypoint.py` checks environment, token and origins, runs Alembic migrations, seeds only when an authorized catalog is present, validates the configured model profile and starts Uvicorn on `0.0.0.0:$PORT`. It does not train a model. A populated volume is not overwritten/reseeded. Keep separate volumes for demo and production; do not share SQLite volume across replicas.

Docker runtime includes application code and runtime dependencies only. Catalogs, respondent rows/IDs, raw ratings, split/fold files, predictions, model files, manifests, development DBs, environment secrets, notebooks and archive files are excluded from Docker context. Runtime package details and exact file whitelist are in [the CBF-only whitelist](./docs/DEPLOYMENT_FILE_WHITELIST.md).

## Manual verification after an approved deployment

Only after the user manually deploys and Railway publishes a domain, verify `/health`, `/ready`, `/docs`, `/openapi.json`, authenticated `/api/v1/reference-data`, `/api/v1/foods`, and a synthetic `/api/v1/recommendations/hybrid` request. Keep the API key server-side in Laravel. Do not send it to browser JavaScript or Blade. Communicate to the UI team that demo allergen records are unverified and the model is exploratory.
