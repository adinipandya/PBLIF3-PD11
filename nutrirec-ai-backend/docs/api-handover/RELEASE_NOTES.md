# Release Notes — Hybrid API Handover

## Academic demo candidate

- Separate Hybrid API base URL; legacy CBF-only API remains distinct.
- Run-002 Random Forest and CBF scoring are exposed through `/api/v1/recommendations/hybrid`.
- API reports dataset/model versions, method, alpha and fallback state.
- Laravel integration remains server-side and keeps the API key away from the browser.
- Phase 17B retest passed semantic consistency: same ranking, candidate IDs, metadata, and non-score fields over three HTTP 200 requests; maximum score delta was `1.4210854715202004e-14` against a fixed `1e-6` tolerance. Exact full-response equality remains a recorded non-blocking FAIL.
- Local backend regression now proves deterministic food-ID tie-breaking for an exactly tied score; live tie behavior remains NOT OBSERVED because the returned candidates did not tie.
- Backend suite: 267 passed, 5 skipped; 2 dependency deprecation warnings. Local Laravel controller tests: 11 passed; frontend helper tests: 7 passed; Vite build passed.
- Live Laravel browser E2E and authenticated Postman collection execution remain pending operator action with locally entered credentials.

No model artifact or credential is distributed in this release package. No clinical-use claim is made.

