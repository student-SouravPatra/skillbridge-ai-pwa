# Tests Overview

Tests are organized alongside each workspace package so CI runs them independently:

| Suite | Path | Command |
|---|---|---|
| API unit & integration (25 tests) | `apps/api/tests/` | `cd apps/api && pytest -v` |
| ML evaluations (BKT, RAG, GBDT, Bias) | `ml/eval_*.py`, `ml/train_job_matcher.py` | `python ml/eval_bkt.py && python ml/eval_rag.py` |
| Frontend E2E (Playwright) | `apps/web/tests/e2e/skillbridge.spec.ts` | `cd apps/web && npx playwright test` |
| Load tests (Locust & k6) | `infra/load_tests/` | `locust -f infra/load_tests/locustfile.py` |
