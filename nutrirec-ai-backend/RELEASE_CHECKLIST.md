# Release Checklist — NutriRec AI Phase 10

## Local technical validation

- [x] Active catalog path/version: `data/Dataset_makanan.xlsx` / `food-v2-demo-PD11-R2` (20 foods).
- [x] Run-002 candidate model validated against pinned checksum, manifest, schema, preprocessing metadata, feature order and dependency versions during container startup.
- [x] Docker ARM64 and Linux AMD64 images built with the final runtime Dockerfile.
- [x] Isolated ARM64 and AMD64 startup/readiness and model-backed Hybrid smoke tests passed.
- [x] Migrations 0001–0005 and initial import (20 foods) succeeded in fresh isolated volumes.
- [x] ARM64 volume persisted 20 foods and candidate model behavior after isolated container restart.
- [x] API auth (401 without key/200 with key), invalid payload (422), configured CORS and rejected CORS origin verified.
- [x] Hybrid request returned three results from run-002; allergen-deny-all profile returned zero; demo warning present.
- [x] Explicit fallback test with an unavailable model path: startup continued only with `HYBRID_CBF_FALLBACK=true`; CBF-only response was observable (`skor_ml=null`) and allergy filtering remained enforced.
- [x] Separate no-model `Dockerfile.cbf-only` image built and smoke-tested locally; it has no model artifact directory and remains an unselected alternative.
- [x] Backend suite with process-level `APP_ENV=development`: 259 passed, 5 skipped, 0 failed. Running without override reads local `.env` demo settings and causes auth-mode test failures; no `.env` was changed.
- [ ] Direct same-profile comparison against prior Phase 8 service: prior port 8799 was not running; not verified.

## Privacy/distribution gate

- [x] Respondent-level survey, identity mapping, splits, predictions, DB and secrets are excluded from final Docker allowlist.
- [x] Model manifest restriction `do_not_commit_or_upload=true` retained.
- [ ] Independent resolution/authorization for external model distribution: outstanding.
- [x] Catalog use authorization: user-confirmed for PBL demo scope; not independent license verification.
- [ ] Railway build upload: blocked because `.railwayignore` currently excludes the model artifacts required by the Dockerfile.

## Manual steps (not performed by agent)

1. Resolve the run-002 artifact's distribution restriction with the authorized artifact/data owners, including respondent-derived and any third-party terms.
2. Decide separately whether the approved model/catalog may be pushed to the specific private GitHub repository and hosted on Railway.
3. If approval is not obtained, do not push/upload this candidate. The local CBF-only Dockerfile is an alternative requiring an explicit project-owner selection and its own source/hosting review.
4. Ensure the deployment folder points to a newly approved private destination (current `origin` is `adinipandya/PBLIF3-PD11.git`; it was not changed).
5. Review all Source Control changes and manually stage/commit/push only approved files. The agent staged nothing.
6. Only after a manual upload approval, reconcile `.railwayignore` with the approved runtime artifacts, set the listed Railway variables/secrets, deploy manually, and verify the resulting HTTPS domain.

**Current verdict:** READY FOR LOCAL DOCKER TEST. NOT READY FOR GITHUB or RAILWAY. Not ready for UI handover because no external API URL exists.
