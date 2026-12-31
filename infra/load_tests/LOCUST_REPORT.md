# Load Test Report (Locust 2.49.0)

**Target**: `http://127.0.0.1:8000` (single Uvicorn worker, SQLite local dev DB, `15` concurrent users, spawn rate `5/s`, `10s` burst).

## Before vs After Startup Pre-Warm (`warm_job_matcher()`)

We discovered during the initial cold run that `joblib.load()` on the GBDT artifact ran lazily inside the first `GET /api/v1/jobs` event loop turn, causing a ~4.6s tail spike across concurrent requests. Pre-warming the model inside FastAPI `lifespan` produced dramatic improvements:

| Metric | Cold Run (before fix) | Warm Run (after `warm_job_matcher()`) | Improvement |
|---|---|---|---|
| Requests completed (10s) | 235 | **523** | **2.23x** |
| Throughput | 22.34 req/s | **51.44 req/s** | **2.30x** |
| Aggregated Median Latency | 110 ms | **50 ms** | **2.20x faster** |
| Aggregated p95 Latency | 3,600 ms | **250 ms** | **14.4x faster** |
| `GET /api/v1/health` p95 | 4,300 ms | **130 ms** (0% fail) | **33x faster** |
| `GET /api/v1/lessons/skills` p95 | 3,600 ms | **230 ms** (0% fail) | **15.6x faster** |
| `GET /api/v1/jobs?page_size=10` p95 | 4,800 ms | **340 ms** (0% fail) | **14.1x faster** |

## Rate Limiter Verification Under Load
On `POST /api/v1/tutor/scam-check` (configured `RATE_LIMIT_TUTOR_PER_MIN=30`), the first 30 requests from `127.0.0.1` succeeded with HTTP `200` and the remaining 22 burst requests correctly returned HTTP `429 RATE_LIMITED`.

## Production Headroom Note
Running behind Gunicorn/Uvicorn with 4 workers, PostgreSQL 16 + `pgvector` HNSW indexes, and Redis 7 rate-limiting/caching will scale far beyond this single-process SQLite benchmark. A `k6` script is also provided in `load_tests/k6_smoke.js`.
