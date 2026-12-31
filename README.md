# SkillBridge AI

> **Free-core, offline-first, voice-first AI mentor PWA** that teaches future-proof skills in local Indian languages and connects learners to nearby work.

- **Launch languages (config-driven)**: English (`en`), Hindi (`hi`), Tamil (`ta`), Telugu (`te`), Bengali (`bn`), Marathi (`mr`)
- **Zero paid dependencies required**: Runs completely with open-source/local providers out of the box (optional Ollama / Whisper / Piper / hosted API behind `.env` flags).
- **Privacy & Trust**: DPDP Act (India) aware, ephemeral voice processing by default, tamper-evident Skill Passport QR credentials, explainable & bias-audited job matching.

## Architecture

```mermaid
flowchart LR
  PWA["Next.js 15 PWA\n(Workbox SW + Dexie IDB)\n6 Languages • Voice-First"] --> API["FastAPI Backend\nJWT + Refresh • RBAC\nRate Limit • DPDP"]
  API --> PG[("PostgreSQL 16\n+ pgvector")]
  API --> RD[("Redis 7")]
  API --> WK["Celery Worker"]
  API --> AI["Safety • RAG • LLM Gateway\nBKT • SM-2 • GBDT Matcher"]
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full offline sync sequence diagram and upgrade paths.

## Quick Start

### 1. Full Stack with Docker Compose (recommended)
```bash
cp .env.example .env
docker compose up -d --build
```
- **Frontend PWA**: `http://localhost:3000`
- **Backend API & OpenAPI Docs**: `http://localhost:8000/docs`

### 2. Local Backend (no Docker needed)
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate      # Windows (or source .venv/bin/activate on Linux/macOS)
pip install -e ".[dev]"
python -m app.db.seed
uvicorn app.main:app --reload --port 8000
```

### 3. Local Frontend & Verification (requires Node 22 + npm registry access)
```bash
cd frontend
npm install
npm run lint && npm run typecheck && npm run build
npm run bundle:check        # checks < 150 KB gzipped JS budget on / and /learn
npx playwright test         # runs E2E suite in tests/e2e/skillbridge.spec.ts
```

### Demo Accounts (dev seed only, password from `DEMO_USER_PASSWORD` env var)
- **Learner**: `learner@skillbridge.org` (or Phone OTP with mock code `123456`)
- **Mentor**: `mentor@skillbridge.org`
- **Employer**: `employer@skillbridge.org`
- **NGO Admin**: `ngo@skillbridge.org`
- **Admin**: `admin@skillbridge.org`

## Key Features Built (P0 / P1 / P2)
- **Onboarding & Modes**: Language picker, voice setup, skippable 9-question placement test, **Beginner** (voice-guided digital/UPI literacy), **Intermediate** (AI for trades: shopkeeper/tailor/farmer), **Pro** (prompting, spreadsheets, coding, freelancing).
- **Offline-First Lesson Engine**: 9 skills, 45 modular lessons (text, audio refs, trade examples, practical task, quiz), downloadable packs with exact byte sizes, Dexie IndexedDB + Workbox SW, idempotent outbox + per-field LWW merge sync.
- **AI Voice Tutor & Scam Checker**: SSE-streaming RAG-grounded answers with lesson citations, prompt-injection defense, toxicity filter, `"I don't know"` hallucination guard, ephemeral STT/TTS adapters, and live **"Is this message a scam?"** SMS checker (`1930` India helpline).
- **Skill Passport & Local Opportunity Board**: SHA-256 + HMAC-SHA256 signed credentials with QR codes and public `/verify/[code]`, 22 seeded Indian jobs with explainable GBDT matches, appeals, and Employer dashboard.
- **Career Coach, Community, NGO & Admin CMS**: Voice resume builder + pure-Python ReportLab PDF CV + mock interview coach; moderated study groups & skill-swap circles with report/block; NGO cohorts with bulk onboarding, anonymized analytics & mock UPI stipends; Admin CMS with AI-assisted drafting requiring human approval (`in_review`) and PII-redacted audit logs.
- **Accessibility & Bandwidth**: WCAG 2.2 AA semantic markup, high-contrast theme, dark mode, adjustable font size, dyslexia-friendly spacing option, and Low-Data mode toggle.

## Verified Metrics Snapshot

| Check | Result |
|---|---|
| Backend Test Suite (`pytest`) | **25/25 passing** (auth, RBAC, DPDP, sync LWW, RAG, safety, passport, jobs, NGO, CMS) |
| Backend Lint (`ruff check`) | **0 errors** |
| Alembic Migration | `c1161d3e6977_initial_schema.py` — `upgrade head` PASS |
| RAG Gold-Set Eval (`ml/eval_rag.py`) | **Recall@3 = 1.000, MRR = 1.000, avg 53.69 ms** |
| BKT Knowledge Tracing (`ml/eval_bkt.py`) | **PASS** (reaches `0.9915` at step 4; slip-resilient) |
| Job Matcher GBDT (`ml/train_job_matcher.py`) | **ROC-AUC = 0.9687, F1 = 0.9337** (synthetic dataset — disclosed in `MODEL_CARD.md`) |
| Fairness Audit (`ml/eval_bias.py`) | Gender DI `0.9098`, Language DI `0.8372`, Region DI `0.8784` (**all pass 80% rule**) |
| Load Test (`load_tests/LOCUST_REPORT.md`) | **51.44 req/s, median 50 ms, p95 250 ms** (15 concurrent users, after `warm_job_matcher()`) |

## Documentation & Reports
- [ARCHITECTURE.md](ARCHITECTURE.md) — System design, sync sequence diagram, DKT/Ed25519 upgrade paths
- [MODEL_CARD.md](MODEL_CARD.md) — Job matcher, RAG, BKT metrics & fairness audit
- [SECURITY.md](SECURITY.md) — OWASP Top 10 controls & secrets policy
- [PRIVACY.md](PRIVACY.md) — DPDP Act (India) posture & ephemeral voice guarantee
- [DECISIONS.md](DECISIONS.md) — Architectural decision records
- [PHASE_REPORT.md](PHASE_REPORT.md) — Phase 0–6 verification report & environment notes
- [load_tests/LOCUST_REPORT.md](load_tests/LOCUST_REPORT.md) — Cold vs warm load benchmark
- [CONTRIBUTING.md](CONTRIBUTING.md) — Adding languages & dev workflow
- [ROADMAP.md](ROADMAP.md) — Post-launch roadmap (IVR/SMS, WhatsApp bot, WebLLM, DigiLocker)
- [implementation_plan.md](../../UserData/GeminiHome/antigravity/brain/3928bc0c-4337-4be8-ab1e-33c0c85b45bd/implementation_plan.md) — Original blueprint

## Screenshots & Lighthouse Note
Because outbound `registry.npmjs.org` (`ECONNRESET`) and Docker Hub (`auth.docker.io EOF`) were unavailable on the build host network, `npm run build` and live frontend browser screenshots / Lighthouse capture could not be executed in this session. Once online, run `docker compose up -d --build` (or `npm run build && npm run start`), execute `npx playwright test`, and drop captured PNGs into `docs/screenshots/`.
