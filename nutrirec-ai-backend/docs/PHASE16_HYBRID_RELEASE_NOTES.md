# Phase 16 hybrid demo package release notes

## Candidate package

- Profile: `phase5_run_002` (Random Forest run `pd11-phase5-rf-exploratory-002`).
- Catalog: `food-v2-demo-PD11-R2`, 20 foods.
- Scoring: existing `hybrid_score = 0.5 * cbf_score + 0.5 * ml_score`.
- Fallback: disabled for the dedicated hybrid deployment; a missing/invalid
  required model prevents startup. The separate CBF-only deployment remains
  unchanged.
- API behavior: existing routes and response fields are retained; response
  metadata distinguishes full hybrid inference from CBF fallback.

## Local validation

The package built and ran locally with isolated MySQL 8.4; migration, catalog
bootstrap, authentication, recommendation, allergen filtering, model-integrity
failure gates, and restart checks passed as listed in
`PHASE16_LOCAL_VALIDATION_REPORT.md`. The local hybrid response is in
`API_HANDOVER_HYBRID.md`.

## Distribution and caveats

This package is prepared for the explicitly confirmed academic demonstration
scope only. The model's run-002 locked-test rating metrics were below the dummy
baseline, and no hybrid ranking superiority or clinical safety is claimed.
No Railway upload or deployment has been performed. The currently active
Railway URL remains the CBF-only service; a hybrid public URL does not yet
exist. See `PHASE16_DISTRIBUTION_AUTHORIZATION.md` for the exact release scope
and exclusions.
