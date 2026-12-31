<div align="center">

<img src="docs/assets/banner.svg" alt="SkillBridge AI — A free, voice-first, offline-ready AI mentor for future-proof skills" width="100%" />

### A free, voice-first, offline-ready AI mentor for future-proof skills

[![CI](https://img.shields.io/badge/CI-GitHub%20Actions%20configured-0F6A63?style=flat-square&logo=githubactions&logoColor=white)](.github/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-C85A17?style=flat-square)](LICENSE)
[![Core Coverage](https://img.shields.io/badge/API%20Core%20Coverage-88%25-166B45?style=flat-square)](#16-testing)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](apps/api/pyproject.toml)
[![Node 22](https://img.shields.io/badge/Node-22-339933?style=flat-square&logo=nodedotjs&logoColor=white)](apps/web/package.json)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-0F6A63?style=flat-square)](CONTRIBUTING.md)

</div>

---

## Table of Contents

1. [Hero & Vision](#skillbridge-ai)
2. [Demo](#2-demo)
3. [The Problem](#3-the-problem)
4. [The Solution](#4-the-solution)
5. [Features](#5-features)
6. [Architecture](#6-architecture)
7. [Tech Stack](#7-tech-stack)
8. [AI and ML](#8-ai-and-ml)
9. [Offline and Performance](#9-offline-and-performance)
10. [Responsible AI](#10-responsible-ai)
11. [Security and Privacy](#11-security-and-privacy)
12. [Accessibility and Languages](#12-accessibility-and-languages)
13. [Quick Start](#13-quick-start)
14. [Usage Guides](#14-usage-guides)
15. [API Reference](#15-api-reference)
16. [Testing](#16-testing)
17. [Project Structure](#17-project-structure)
18. [Roadmap](#18-roadmap)
19. [Limitations and Disclaimers](#19-limitations-and-disclaimers)
20. [Contributing, License, Acknowledgments & Contact](#20-contributing-license-acknowledgments--contact)
21. [FAQ](#21-faq)

---

## 2. Demo

> **Deployment & Screenshot Status (honest disclosure)**: Not yet publicly deployed. On the build host used to create `v0.1.0`, outbound `registry.npmjs.org` (`ECONNRESET`) and Docker Hub (`auth.docker.io EOF`) were unreachable, so `next build`, Playwright E2E, Lighthouse, and live UI browser screenshots could not be captured yet. No placeholder or fabricated screenshots are included.

Once running locally on an internet-connected machine:
```bash
docker compose up -d --build
# Open http://localhost:3000 (Web PWA) and http://localhost:8000/docs (OpenAPI)
# Capture E2E & screenshots via:
cd apps/web && npx playwright test
```

![SkillBridge AI Social Preview](docs/assets/social-preview.png)

---

## 3. The Problem

AI-era upskilling platforms overwhelmingly assume fast broadband, English fluency, expensive laptops, and monthly subscriptions — locking out the people who need affordable digital resilience most:

- **Persistent connectivity & affordability gaps**: According to the [ITU *Facts and Figures 2024*](https://www.itu.int/itu-d/reports/statistics/facts-figures-2024/) and [ITU *Facts and Figures 2025*](https://www.itu.int/itu-d/reports/statistics/facts-figures-2025/), **2.2 billion people** remained offline in 2025 (down from 2.6 billion in 2024), with internet use at **94%** in high-income economies versus **23%** in low-income regions. Mobile broadband remained poorly affordable in roughly 60% of low- and middle-income markets.
- **High-bandwidth assumptions fail on budget phones**: Even where basic 4G/5G signals exist, 5G covered 84% of people in high-income countries versus just **4%** in low-income countries ([ITU 2024/2025](https://www.itu.int/itu-d/reports/statistics/facts-figures-2025/)). Heavy web apps and auto-playing video consume prepaid data packs quickly.
- **Informal-sector workers need practical, trade-relevant training**: According to [ILO employment analyses](https://www.ilo.org/publications/flagship-reports/world-employment-and-social-outlook) and the *India Employment Report* ([Data for India summary](https://www.dataforindia.com/informal-employment/)), around **90%** of India's workforce works in informal employment — shopkeepers, tailors, farmers, drivers, and gig workers who gain immediately from safe UPI literacy, polite customer messages, and simple bookkeeping rather than abstract theory.
- **Language barriers**: Per the **Census of India 2011 (Table C-16: Population by Mother Tongue)** (Ministry of Home Affairs / ORGI), just five Indian languages — **Hindi (43.63%)**, **Bengali (8.03%)**, **Marathi (6.86%)**, **Telugu (6.70%)**, and **Tamil (5.70%)** — represent **70.92%** of India's population as first languages. English-only learning excludes hundreds of millions of capable learners.

---

## 4. The Solution

**SkillBridge AI** is a free-core, open-source, voice-first, offline-ready Progressive Web App (PWA) designed for budget Android phones, intermittent networks, and local Indian languages. It teaches practical AI-era skills, verifies learning with tamper-evident QR micro-credentials, and connects learners to nearby gigs, apprenticeships, and jobs.

### Who It Is For
- **First-time smartphone & UPI users** learning digital safety without fear of scams.
- **Trade & informal-sector workers** (shopkeepers, tailors, farmers, drivers) using AI to save time and increase income.
- **Youth, students & career switchers** building prompt, spreadsheet, coding, and freelance portfolios.
- **Local employers, cooperatives & NGOs** hiring verified local talent or managing sponsored skilling cohorts.

### Learning Modes

| Mode | Target Learner | Core Focus | UX Design |
|---|---|---|---|
| **Beginner** | First-time digital / low-literacy users | Smartphone basics, safe UPI, spotting scams, online forms, first AI prompts | Large 56px touch targets, icons + labels, voice playback on every step, one clear action per screen |
| **Intermediate** | Shopkeepers, tailors, farmers, service workers | Customer replies, translation, daily cash/UPI bookkeeping, local marketing | Task-based real-life trade scenarios, reusable message templates, practical checklists |
| **Pro** | Emerging digital & freelance talent | Prompt engineering, automation workflows, spreadsheet analytics, web coding, interviews | Portfolio tasks, structured JSON/formula drills, mock interviews, Skill Passport credentials |

---

## 5. Features

- **AI Voice Tutor** — Speak or type in your language and receive step-by-step explanations grounded strictly in lesson sources, plus a live *"Is this message a scam?"* SMS checker (`1930` India helpline).
- **Lessons & Offline Packs** — 9 skills and 45 modular lessons (text, audio refs, trade examples, practical task, quiz) downloadable as compact packs with exact byte sizes for zero-data study.
- **Adaptive Learning** — Skippable 9-question placement test, Bayesian Knowledge Tracing mastery scores, SM-2 spaced-repetition reviews, and gentle promotion/demotion suggestions with manual override.
- **Skill Passport** — Tamper-evident micro-credentials signed with SHA-256 + HMAC-SHA256, dynamic-imported QR codes, public `/verify/[code]` verifier, sharing pause toggle, and human review appeals.
- **Local Opportunity Board** — 22 seeded Indian gigs, apprenticeships, part-time, full-time, and freelance roles filtered by city, level, and remote eligibility with plain-language match explanations.
- **AI Career Coach** — Voice-assisted resume builder, one-click ATS-friendly PDF CV generation (pure-Python ReportLab), and STAR-method mock interview practice with rubric feedback.
- **Community & Skill Swap** — Moderated study groups, mentor Q&A, peer-to-peer skill-swap circles, automated toxicity hold, and user report/block tools.
- **NGO & Government Dashboard** — Cohort creation, bulk learner onboarding, **anonymized** impact analytics (zero PII exposed), and P2 mock UPI stipend tracking.
- **Employer Dashboard** — Post local roles, search candidates by cryptographically verified Skill Passport credentials, manage applicants, and message learners directly.
- **Admin CMS** — Author lessons with AI-assisted drafting where AI drafts are **forced into `in_review`** for mandatory human approval before publication, plus moderation queue and redacted audit logs.

---

## 6. Architecture

### System Architecture

```mermaid
flowchart TB
  subgraph Client["Low-End Android / Browser PWA (/apps/web)"]
    UI["Next.js 15 App Router (RSC)\nTailwind CSS v4 • 6 Languages (next-intl)"]
    SW["Service Worker (public/sw.js)\nCache-First Static • SWR Lessons\nDedicated Pack Cache • Offline Fallback"]
    IDB["Dexie IndexedDB\nlessonPacks • lessons • quizzes\nattemptsOutbox • completedLessonsOutbox"]
    VOICE["Voice Layer\nWeb Speech API (zero download)\nOptional Ephemeral Whisper/Piper"]
    LOCALLLM["Optional On-Device LLM\nWebLLM / Transformers.js (opt-in)"]
  end

  subgraph Edge["Docker Compose Runtime (/infra)"]
    API["FastAPI Backend (/apps/api)\nJWT + Refresh Rotation • RBAC\nRate Limiter • DPDP Endpoints"]
    PG[("PostgreSQL 16 + pgvector\n24 Tables + 384-d Embeddings")]
    RD[("Redis 7\nRate Limits • Broker • Cache")]
    WK["Celery Worker\nRAG Re-index • Quiet-Hours Dispatch"]
  end

  subgraph AI["Pluggable AI/ML Layer (/ml & /apps/api/app/ai)"]
    SAFE["Safety Pipeline\nPrompt Injection • Toxicity\nHallucination Guard • PII Redactor"]
    RAG["Multilingual RAG\n384-d Hash/Concept Bridge (default)\nSwap: multilingual-e5-small"]
    LLM["LLM Gateway\n1. GroundedLocalProvider (default)\n2. Ollama (self-hosted)\n3. Hosted API (feature flag)"]
    BKT["Adaptive Engine\nBayesian Knowledge Tracing\nSM-2 Spaced Repetition"]
    MATCH["Job Matcher\nEmbeddings + HistGradientBoosting\nProtected Attrs Excluded"]
  end

  UI --> SW
  UI --> IDB
  UI --> VOICE
  UI -. "opt-in" .-> LOCALLLM
  UI -- "HTTPS / SSE + Sync" --> API
  API --> PG
  API --> RD
  API --> WK
  WK --> PG
  WK --> RD
  API --> SAFE --> LLM
  API --> RAG --> PG
  API --> BKT --> PG
  API --> MATCH --> PG
```

### Sequence: Voice Question → Retrieved Answer → Spoken Reply

```mermaid
sequenceDiagram
  actor Learner
  participant Web as PWA (/apps/web)
  participant Speech as Web Speech API / Whisper
  participant API as FastAPI (/tutor/chat)
  participant Safe as Safety Guards
  participant RAG as RAG (pgvector / cosine)
  participant LLM as LLM Gateway

  Learner->>Web: Tap mic & speak in local language
  Web->>Speech: Transcribe speech (ephemeral, discarded immediately)
  Speech-->>Web: Transcript text
  Web->>API: POST /api/v1/tutor/chat (SSE stream)
  API->>Safe: Inspect prompt-injection & toxicity
  alt Unsafe input
    Safe-->>Web: Safe refusal SSE event (redacted audit log)
  else Safe input
    API->>RAG: Embed query (384-d) & retrieve top-K lesson chunks
    RAG-->>API: Chunks + cosine similarity scores
    alt Below RAG_MIN_SIMILARITY (0.14)
      API-->>Web: Localized "I don't know based on available lessons"
    else Grounded match
      API->>LLM: Stream step-by-step response strictly from chunks
      LLM-->>Web: SSE tokens + lesson citations + model_version
      API->>API: Write redacted AuditLog entry
    end
  end
  Web->>Speech: Read reply aloud (opt-in Speak button)
  Speech-->>Learner: Spoken reply in learner's language
```

**Component Summary**:
- `/apps/web` renders Server Components by default, splits heavy modules (`qrcode`, voice recorder, optional local ML), caches static assets + downloaded lesson packs via `public/sw.js`, and stores offline progress in Dexie IndexedDB.
- `/apps/api` serves typed OpenAPI endpoints with Argon2id + rotating JWT refresh tokens, RBAC, sliding-window rate limiting, and DPDP data rights.
- `PostgreSQL 16 + pgvector` stores 24 relational tables alongside 384-d embeddings (`JSON` fallback on SQLite for fast unit tests).
- `Redis 7 + Celery` powers distributed rate limiting, OTP hooks, quiet-hours notification deferral, and background RAG re-indexing jobs.

See [ARCHITECTURE.md](ARCHITECTURE.md) and [`docs/adr/`](docs/adr/) for detailed design decisions.

---

## 7. Tech Stack

| Layer | Technology | Why Chosen |
|---|---|---|
| Frontend PWA | Next.js 15 (App Router), TypeScript, Tailwind CSS v4 | Fast Server Components, route splitting, CSS-first tokens, mobile-first ergonomics |
| Offline & Storage | Service Worker (`sw.js`, Workbox strategies) + Dexie IndexedDB | Explicit pack caching, zero-signal study, structured outbox queues |
| Localization | `next-intl` + config registry (`packages/language-config`) | Add Indian languages via JSON/config without touching UI components |
| Backend API | FastAPI (Python 3.12+), SQLAlchemy 2.0 async, Pydantic V2, Alembic | Async SSE streaming, strict validation, automatic OpenAPI docs |
| Database & Vectors | PostgreSQL 16 + `pgvector` (SQLite JSON fallback for tests) | Single relational + vector store; zero extra vector SaaS dependency |
| Queue & Cache | Redis 7 + Celery | Reliable rate limiting and quiet-hours background jobs |
| AI / ML | Pluggable LLM Gateway, Whisper/Piper adapters, BKT, `scikit-learn` GBDT | Zero mandatory paid APIs; runs locally out of the box |
| PDF Generation | ReportLab (pure Python) | Free CV PDF export with zero headless browser overhead |
| DevOps & Testing | Docker Compose, GitHub Actions, Ruff, Pytest, Playwright, Locust, k6 | Full CI quality gates including Gitleaks secret scanning |

---

## 8. AI and ML

Full documentation, failure modes, and synthetic-data disclosures live in **[MODEL_CARD.md](MODEL_CARD.md)**.

- **LLM Gateway (`apps/api/app/ai/llm_gateway.py`)**: Defaults to zero-key `GroundedLocalProvider` (deterministic RAG-grounded synthesizer). Swap via `.env` to self-hosted `ollama` (`qwen2.5:3b` / `gemma2:2b`) or optional `hosted_openai_compat` (gated behind `ENABLE_HOSTED_LLM=true`).
- **RAG & Embeddings (`apps/api/app/ai/rag.py`, `embeddings.py`)**: Zero-weight 384-d Unicode word + char-ngram + cross-lingual concept-bridge embedder (`local-multilingual-hash-v1`) out of the box; swap to `intfloat/multilingual-e5-small` via `ml/download_models.py --embeddings`.
- **Speech (STT/TTS)**: Browser Web Speech API runs client-side with zero downloads. Optional server adapters wrap `faster-whisper` (`tiny`/`small`) and `Piper` TTS ephemerally.
- **Knowledge Tracing (`apps/api/app/ai/bkt.py`)**: 4-parameter Bayesian Knowledge Tracing paired with SM-2 spaced repetition; [ADR-004](docs/adr/004-knowledge-tracing-bkt-to-dkt.md) documents the PyTorch DKT upgrade path.
- **Job Matching (`ml/train_job_matcher.py`)**: Embedding cosine similarity + `HistGradientBoostingClassifier` re-ranker pre-warmed at API startup. Trained on an **explicitly synthetic** dataset (`n=3,600`).

### Measured Evaluation Metrics

| Component | Metric | Measured Result | Notes |
|---|---|---|---|
| RAG (`ml/eval_rag.py`) | Recall@3 / MRR / Avg Latency | **1.000 / 1.000 / 53.69 ms** | 12-query gold set (`en`, `hi`, `ta`); SQLite scan |
| BKT (`ml/eval_bkt.py`) | Step-4 Mastery / Post-Slip | **0.9915 / 0.9702** | Monotonic convergence, slip resilient (`PASS`) |
| Job Matcher (`ml/train_job_matcher.py`) | ROC-AUC / F1 / Prec / Rec | **0.9687 / 0.9337 / 0.9316 / 0.9358** | **Synthetic** holdout (`n=900`); re-train on real data |
| Fairness Audit (`ml/eval_bias.py`) | Gender / Lang / Region DI | **0.9098 / 0.8372 / 0.8784** | All pass the 80% disparate impact rule |

---

## 9. Offline and Performance

- **Downloadable Lesson Packs**: Explicit byte size shown before downloading (`~1.2 MB` per 5-lesson pack including compressed Opus audio budget). Stored in Dexie IndexedDB and dedicated `skillbridge-packs-v1` SW cache.
- **Conflict Resolution (`POST /api/v1/sync/push`)**: Append-only idempotent quiz attempts (`client_id`), union-merge completed lessons, and **per-field Last-Write-Wins (LWW)** profile merging via `version_map`.
- **Low-Data Mode**: Hides images/video globally so prepaid users keep strictly text + compressed audio.
- **Lazy-Loaded Heavy Assets**: `qrcode` is dynamically imported only on `/passport`; optional on-device LLM (`WebLLM` / `Transformers.js`) is gated behind user opt-in.
- **Bundle Budget Script**: `apps/web/scripts/check-bundle.mjs` checks `< 150 KB` gzipped initial JS on `/` and `/learn` (pending first online `next build`).
- **Lighthouse Audit**: *Pending* — cannot be run until `npm install && next build` succeeds on a host with npm registry access. Target: Performance `>= 90` on throttled low-end Android, LCP `< 2.5s` on 3G-Fast.
- **Measured Backend Load Test ([`infra/load_tests/LOCUST_REPORT.md`](infra/load_tests/LOCUST_REPORT.md))**:
  - 15 concurrent users, 10s burst on single-worker Uvicorn + SQLite:
  - Cold run (lazy GBDT load): `22.34 req/s`, median `110 ms`, p95 `3,600 ms`.
  - **Warm run (after `warm_job_matcher()` startup pre-warm)**: **`51.44 req/s` (2.3x)**, **median `50 ms`**, **p95 `250 ms` (14.4x faster)**, `0%` errors on `/health`, `/lessons/skills`, `/lessons`, and `/jobs`.

---

## 10. Responsible AI

- **Hallucination Guard**: Tutor responses require retrieved chunks with similarity `>= 0.14` (`RAG_MIN_SIMILARITY`) and always attach clickable source lesson citations; out-of-scope queries return a localized `"I don't know"` refusal.
- **Safety Filters**: Prompt-injection detection, multilingual toxicity blocking/moderation hold, and automatic PII redaction across logs and `audit_logs`.
- **Bias Auditing**: Protected attributes (gender, language, region) are **excluded** from job-matcher features and audited separately across selection rate and Equal Opportunity (TPR) gap in `ml/eval_bias.py`.
- **Human Override & Appeals**: Learners can override adaptive mode suggestions anytime, appeal credential/application decisions, and every AI-drafted CMS lesson requires human approval (`in_review → published`).
- **Explainable Recommendations**: Every job card displays a plain-language reason (e.g., *"Matched because you practiced Safe UPI & Scam Defense and you live in Pune."*).

---

## 11. Security and Privacy

- **DPDP Act (India) Aware**: Aligned with the [Digital Personal Data Protection Act, 2023](https://www.meity.gov.in/content/digital-personal-data-protection-act-2023) — explicit granular `consent_records`, data minimization, **Right to Export** (`GET /api/v1/users/me/export`), **Right to Erasure** (`DELETE /api/v1/users/me`), minor/guardian consent gate (`is_minor`), and zero data selling.
- **Ephemeral Voice Processing**: Recordings sent to `/api/v1/tutor/stt` are deleted immediately after transcription unless `store_voice_opt_in=true`.
- **Security Controls**: Argon2id password hashing, 15-min JWT + rotating single-use refresh tokens, RBAC + ownership checks, CSP/HSTS-ready security headers, rate limiting, and Gitleaks + Dependabot in CI.
- Read full details in [SECURITY.md](SECURITY.md) and [PRIVACY.md](PRIVACY.md).

---

## 12. Accessibility and Languages

- **WCAG 2.2 AA Design**: Semantic landmarks (`header`, `nav`, `main`), skip link, visible `3px` focus rings, `prefers-reduced-motion`, large `48–56px` touch targets, icon + label pairing, light/dark/high-contrast themes, adjustable font scale (`90%–135%`), and dyslexia-friendly spacing toggle. *(Automated Lighthouse/axe verification pending first online `next build`.)*
- **6 Launch Languages**: English (`en`), हिन्दी (`hi`), தமிழ் (`ta`), తెలుగు (`te`), বাংলা (`bn`), मराठी (`mr`) — all 6 translation bundles verified at `76` keys with `0` missing keys vs `en.json`.
- **Add a New Language in 4 Steps**: Update `packages/language-config/languages.json` + `apps/web/src/i18n/config.ts`, add `apps/web/messages/<code>.json`, add a row in `apps/api/app/db/seed_data.py`, and add `<code>` to `apps/web/src/middleware.ts`.

---

## 13. Quick Start

### Prerequisites
- Docker Desktop (recommended) **or** Python 3.12+ & Node.js 22+
- Git

### Option A: Docker Compose (Full Stack)
```bash
git clone https://github.com/student-SouravPatra/skillbridge-ai-pwa.git
cd skillbridge-ai
cp .env.example .env
make dev   # or: docker compose up -d --build
```
- **Web PWA**: `http://localhost:3000`
- **API OpenAPI Docs**: `http://localhost:8000/docs`

### Option B: Local API + SQLite (No Docker Needed)
```bash
cd apps/api
python -m venv .venv
# Linux/macOS: source .venv/bin/activate  |  Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m app.db.seed
uvicorn app.main:app --reload --port 8000
```

### Option C: Local Web (Node 22)
```bash
cd apps/web
npm install
npm run dev
```

### Seeded Dev Demo Accounts
> Dev-only convenience when `SEED_DEMO_DATA=true`. Password is read from `DEMO_USER_PASSWORD` in `.env` (default fallback in local dev: see `apps/api/app/core/config.py`).

| Role | Email | Phone OTP (mock) | Start Mode |
|---|---|---|---|
| Learner | `learner@skillbridge.org` | `+919000000001` / OTP `123456` | Beginner (has 1 verified credential) |
| Mentor | `mentor@skillbridge.org` | `+919000000002` / OTP `123456` | Pro |
| Employer | `employer@skillbridge.org` | `+919000000100` / OTP `123456` | Employer Dashboard |
| NGO Admin | `ngo@skillbridge.org` | `+919000000003` / OTP `123456` | NGO Cohort Dashboard |
| Admin | `admin@skillbridge.org` | `+919000000004` / OTP `123456` | Admin CMS & Audit Logs |

---

## 14. Usage Guides

- **Beginner Mode**: Open `/en/onboarding` (or switch language to `/hi`, `/ta`, `/te`, `/bn`, `/mr`) → pick language → test voice guidance → skip or take placement → open `/en/learn?mode=beginner` → download **Safe UPI & Scam Defense** pack → tap **Listen aloud** → toggle offline mode and complete a quiz → reconnect and press **Sync**.
- **Intermediate Mode**: Open `/en/learn?mode=intermediate` → pick a trade (shopkeeper, tailor, farmer) → practice polite payment reminders and daily Cash/UPI logs → open `/en/tutor` and test the **Scam Checker** tab with a sample suspicious SMS → build and download a PDF CV at `/en/career`.
- **Pro Mode**: Open `/en/learn?mode=pro` → complete prompt engineering, SUMIFS analytics, and freelance prep lessons → verify your QR credential at `/en/passport` and `/en/verify/<code>` → browse explainable matches at `/en/jobs` and practice STAR mock interviews at `/en/career`.

---

## 15. API Reference

Interactive OpenAPI 3.1 docs are served at **`http://localhost:8000/docs`** (`/api/v1/openapi.json`).

**Router Groups (15)**: `/health`, `/auth`, `/users`, `/lessons`, `/quiz`, `/mastery`, `/tutor`, `/passport`, `/jobs`, `/employer`, `/career`, `/community`, `/ngo`, `/admin`, `/sync`.

```bash
# Health check
curl http://localhost:8000/api/v1/health

# Browse 6 launch languages
curl http://localhost:8000/api/v1/lessons/languages

# Check a suspicious SMS (P2 Scam Checker)
curl -X POST http://localhost:8000/api/v1/tutor/scam-check \
  -H "Content-Type: application/json" \
  -d '{"message":"URGENT! Share OTP and enter UPI PIN to receive refund bit.ly/test"}'

# Stream RAG-grounded AI Tutor response (SSE)
curl -N -X POST http://localhost:8000/api/v1/tutor/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Never enter UPI PIN to receive money?","language":"en","trade":"shopkeeper","mode":"beginner"}'

# Public Skill Passport verification
curl http://localhost:8000/api/v1/passport/verify/SB-INVALID-000
```

---

## 16. Testing

```bash
# API tests + core coverage + lint
cd apps/api
pytest -v
pytest --cov=app.ai --cov=app.services --cov=app.core --cov=app.models --cov=app.schemas --cov-report=term-missing
ruff check app tests
alembic upgrade head

# ML evaluation suite (from repo root)
python ml/eval_bkt.py
python ml/eval_rag.py
python ml/train_job_matcher.py
python ml/eval_bias.py

# Web checks (requires npm registry access)
cd apps/web
npm run lint && npm run typecheck && npm run build && npm run bundle:check
npx playwright test
```

**Current Verified Results**:
- `pytest`: **25 passed**, 1 Starlette `httpx2` deprecation warning
- Core logic coverage (`app.ai`, `app.services`, `app.core`, `app.models`, `app.schemas`): **88%**
- `ruff check app tests`: **0 errors**
- `alembic upgrade head`: **PASS**
- ML suite: BKT **PASS**, RAG Recall@3 **1.000** / MRR **1.000**, GBDT ROC-AUC **0.9687**, Bias Audit **all PASS (80% rule)**
- Static i18n check: 6 locales × `76` keys (`0` missing), 3 PWA PNG icons valid, 17 Next.js routes present
- Frontend `npm run build`, Playwright E2E, and Lighthouse: **pending** (blocked by host `ECONNRESET` / `EOF` on npm & Docker Hub)

---

## 17. Project Structure

```text
skillbridge-ai/
├── apps/
│   ├── web/                    # Next.js 15 PWA (Tailwind v4, next-intl, Workbox SW, Dexie IDB)
│   └── api/                    # FastAPI backend (SQLAlchemy 2.0, Alembic, 15 routers, Celery)
├── ml/                         # BKT/RAG/Bias evals, GBDT training script, optional model downloader
├── content/                    # Lesson pack docs & corpus/dataset/model LICENSES.md
├── packages/
│   └── language-config/        # Shared canonical 6-language JSON registry
├── infra/
│   ├── load_tests/             # Locust + k6 scripts and measured LOCUST_REPORT.md
│   └── scripts/                # download_models.sh / download_models.ps1
├── docs/
│   ├── adr/                    # 5 Architecture Decision Records
│   └── assets/                 # banner.svg & 1280×640 social-preview.png
├── tests/                      # Top-level test suite index
├── .github/                    # CI workflow (w/ Gitleaks), Dependabot, CODEOWNERS, templates
├── docker-compose.yml          # db (pgvector), redis, api, worker, web
├── Makefile                    # setup, dev, test, lint, demo, download-models
├── ARCHITECTURE.md  MODEL_CARD.md  SECURITY.md  PRIVACY.md
├── CONTRIBUTING.md  CODE_OF_CONDUCT.md  ROADMAP.md  CHANGELOG.md  LICENSE
└── .env.example
```

---

## 18. Roadmap

- **Shipped (`v0.1.0`)**: Full monorepo, 6 languages, 45 lessons, 22 jobs, offline PWA & sync engine, RAG + safety tutor, scam checker, BKT/SM-2, Skill Passport QR verifier, PDF CV, community, NGO & Admin CMS dashboards, CI, ADRs, Locust benchmark.
- **In Progress**: Online `next build`, bundle budget confirmation, Playwright E2E screenshots, Lighthouse mobile audit, native-speaker Opus audio recordings, larger 6-language RAG gold set.
- **Planned**: 14+ Indian languages, feature-phone **SMS/IVR gateway**, opt-in **WhatsApp bot**, lazy-loaded **WebLLM / Transformers.js** on-device LLMs, **Ed25519 / W3C VC / DigiLocker** bridge, real NGO cohorts & licensed UPI stipend payouts.

See [ROADMAP.md](ROADMAP.md) for details.

---

## 19. Limitations and Disclaimers

- **Prototype status (`v0.1.0`)**: Not yet hardened with production infrastructure, external penetration testing, or live user pilots.
- **Mocked external services**: Phone OTP / SMS (`OTP_PROVIDER=mock`), push notifications, and cohort UPI stipends are mocked behind swappable interfaces.
- **Synthetic ML data**: The job-matching GBDT model is trained on a synthetic dataset and must be re-trained and re-audited on consented real outcomes before production hiring decisions.
- **AI limitations**: Automated tutors and rule-based scam checkers can make mistakes. Always verify important financial, legal, medical, or career decisions with official sources (`1930` / `cybercrime.gov.in` in India).
- **Not legal or career advice**: SkillBridge AI documentation and outputs are informational and educational only.

---

## 20. Contributing, License, Acknowledgments & Contact

- **Contributing**: Read [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- **License**: Released under the [MIT License](LICENSE). Corpus, dataset, and optional model licenses are tracked in [content/LICENSES.md](content/LICENSES.md).
- **Acknowledgments**: Built on open-source ecosystems — Next.js, FastAPI, PostgreSQL & `pgvector`, Redis, Celery, Dexie, `next-intl`, `scikit-learn`, ReportLab, and community open-speech tools (Whisper, Piper, Ollama).
- **Contact**: Open an issue or discussion on this repository, or use **GitHub Private Security Advisories** for security reports.

---

## 21. FAQ

<details>
<summary><strong>Is SkillBridge AI really free with no paid API key required?</strong></summary>

Yes. Out of the box, the API runs with `LLM_PROVIDER=grounded_local`, `EMBEDDING_PROVIDER=local_multilingual_hash`, Web Speech API fallback, and pure-Python ReportLab PDF export. Ollama, Whisper, Piper, and hosted APIs are strictly optional flags in `.env`.
</details>

<details>
<summary><strong>Are my voice recordings stored on the server?</strong></summary>

No. Audio is processed ephemerally and deleted immediately by default. Storage occurs only if you explicitly enable `store_voice_opt_in` in Settings.
</details>

<details>
<summary><strong>How does offline learning work on cheap phones?</strong></summary>

Download a compact lesson pack in the Learn Hub (exact byte size shown upfront). Lessons and quizzes are saved in IndexedDB (Dexie) and the service worker pack cache; progress queues locally and syncs with idempotent replay + per-field LWW conflict resolution when back online.
</details>

<details>
<summary><strong>Can I add another Indian language?</strong></summary>

Yes — no component or schema changes needed. Follow the 4 config steps in [CONTRIBUTING.md](CONTRIBUTING.md#adding-a-new-language-4-config-steps).
</details>

<details>
<summary><strong>Is the job-matching model biased?</strong></summary>

Protected attributes (gender, language, region) are excluded from model features, and our synthetic holdout bias audit passes the 80% disparate impact rule across all three dimensions. See [MODEL_CARD.md](MODEL_CARD.md) for exact figures and the caveat that real-world hiring data must be re-audited before production use.
</details>
