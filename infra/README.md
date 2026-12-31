# Infrastructure & Load Testing

- `load_tests/locustfile.py`: Locust benchmark script (`infra/load_tests/LOCUST_REPORT.md` records measured results).
- `load_tests/k6_smoke.js`: k6 smoke/load test script (`p(95)<500ms`, `<1%` errors).
- `scripts/download_models.sh` & `scripts/download_models.ps1`: Wrappers around `ml/download_models.py` for optional self-hosted ML weights.
- Root `docker-compose.yml` orchestrates `db` (`pgvector/pgvector:pg16`), `redis` (`redis:7-alpine`), `api` (`/apps/api`), `worker` (Celery), and `web` (`/apps/web`).
