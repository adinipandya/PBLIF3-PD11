# NutriRec AI Railway Hybrid demo runtime

This is a separately assembled clean deployment source for a limited academic
demonstration. It has no Git history and is not the primary development
repository. The runtime uses FastAPI, Alembic, a managed MySQL-compatible
database, the run-002 Random Forest candidate, and the matching 20-food
catalog. It preserves the established API routes and X-API-Key authentication.

## Local image

From the clean deployment root, build with:

```sh
docker build --file nutrirec-ai-backend/Dockerfile.hybrid \
  --tag nutrirec-ai:hybrid-phase16-local .
```

The image uses `HYBRID_MODEL_PROFILE=phase5_run_002`,
`HYBRID_MODEL_CANDIDATE_DIR=/app/model_bundle`, and
`HYBRID_CBF_FALLBACK=false`. It listens on `0.0.0.0:$PORT` and uses `/ready` as
the health-check path. Startup runs migrations, seeds only an empty food table,
validates model metadata/checksums, and refuses to start when a required model
is absent or invalid.

## Required runtime settings

Set `APP_ENV=demo`, `DEBUG=false`, `DEMO_MODE=true`,
`API_ACCESS_TOKEN=<new server-side secret of at least 32 characters>`,
`ALLOWED_ORIGINS=<exact Laravel origin>`,
`DATABASE_URL=<Railway MySQL private reference>`,
`DATASET_VERSION=food-v2-demo-PD11-R2`,
`HYBRID_MODEL_PROFILE=phase5_run_002`,
`HYBRID_MODEL_CANDIDATE_DIR=/app/model_bundle`,
`HYBRID_CBF_FALLBACK=false`, and Railway's injected `PORT`. Do not put the API
token in JavaScript, Postman shared environments, source control, or logs.

## Scope

This is not a production-validated or clinical system. Use the release scope,
model card, API handover, and local validation report in `api-handover/`.
No public hybrid Railway URL has been assigned and no external deployment was
performed during Phase 16. The existing public CBF-only service is separate.
