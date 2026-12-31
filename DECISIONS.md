# Architectural & Design Decisions Log

This document records non-obvious engineering choices and resolutions to ambiguous requirements.

## DEC-001: Dual-Compatible Database Layer (PostgreSQL + pgvector in Docker, SQLite fallback for fast unit tests)
- **Context**: Production & Docker Compose require PostgreSQL 16 + `pgvector` for relational storage and 384-dim lesson embeddings. Unit tests and CI smoke checks benefit from zero-service isolated SQLite runs.
- **Decision**: Use a custom SQLAlchemy `TypeDecorator` (`EmbeddingVector(384)`) that renders native `vector(384)` on PostgreSQL (`pgvector`) and JSON float arrays on SQLite. Use native cosine distance `<=>` via SQL on PostgreSQL and exact cosine similarity in Python on SQLite.
- **Trade-off**: Slight query abstraction helper in `rag.py`; massive gain in testability and offline developer speed.

## DEC-002: Zero-Weight Default AI/ML Providers (Free-Core & Offline-Safe)
- **Context**: No paid API may be required for core experience, and `docker-compose up` should start cleanly without downloading multi-GB model weights.
- **Decision**:
  - `LLM_PROVIDER=grounded_local` synthesizes structured, step-by-step multilingual tutoring answers strictly grounded in retrieved lesson chunks with mandatory citations and an explicit "I don't know" refusal path. Self-hosted `ollama` and optional `hosted_openai_compat` plug into the exact same `LLMProvider` interface.
  - `EMBEDDING_PROVIDER=local_multilingual_hash` produces deterministic 384-dim embeddings combining Unicode character n-grams + curated cross-lingual domain keyword bridges (`en`/`hi`/`ta`/`te`/`bn`/`mr`) so Indic queries retrieve relevant lessons offline immediately. `sentence_transformers` (`intfloat/multilingual-e5-small`) is swappable via `.env`.
  - Speech uses browser Web Speech API as zero-latency default plus ephemeral backend `Whisper`/`Piper` adapters behind `STT_PROVIDER` / `TTS_PROVIDER`.

## DEC-003: Next.js 15 + Tailwind CSS v4 + System/Indic Font Stack
- **Context**: Performance budget requires initial JS `< 150 KB` gzipped on `/` and `/learn`, LCP `< 2.5s` on 3G-Fast, and Lighthouse `>= 90` on low-end Android.
- **Decision**: Use Next.js App Router with Server Components by default, Tailwind CSS v4 CSS-first `@theme` tokens, tree-shaken `lucide-react` icons, and zero render-blocking external font requests (native system + Noto Sans Indic fallback stack; opt-in dyslexia font uses relaxed spacing + wide-glyph stack).

## DEC-004: Workbox-Compatible Service Worker Without Heavy Build Plugin Lock-in
- **Context**: Next.js 15/16 Turbopack/webpack PWA plugins can produce bloated runtime bundles or break SSR builds.
- **Decision**: Ship a clean, audited, versioned `public/sw.js` implementing Workbox caching strategies (Cache-First for static assets & icons, Stale-While-Revalidate for lesson APIs, Network-First with offline fallback page for navigations, explicit cache bucket for downloadable lesson packs) alongside a `workbox-window` registration helper and full Dexie IndexedDB offline storage.

## DEC-005: Tamper-Evident Skill Passport Signatures
- **Context**: Micro-credentials need QR codes and public tamper-evident verification.
- **Decision**: Canonicalize credential payload JSON (sorted keys, UTF-8), hash with SHA-256 (`payload_hash`), and sign with HMAC-SHA256 using `PASSPORT_SIGNING_SECRET` (with `key_id` rotation metadata; interface supports drop-in Ed25519 upgrade). Public `/verify/[code]` recomputes hash and constant-time verifies signature.

## DEC-006: Synthetic Training Data Disclosure for Job Matcher
- **Context**: No proprietary real-world Indian learner-job dataset is included.
- **Decision**: Generate a reproducible, domain-realistic synthetic dataset in `ml/train_job_matcher.py` explicitly labeled as synthetic in `MODEL_CARD.md`. Strictly exclude gender, language bias markers, and region identity from GBDT features; evaluate demographic parity and equal opportunity separately in `ml/eval_bias.py`.

## DEC-007: Non-Blocking Local Dev Secrets & Mock Providers
- **Context**: Dev OTP, SMS, and UPI stipends must work offline without paid gateways.
- **Decision**: All three sit behind provider interfaces (`OTPProvider`, `NotificationProvider`, `StipendPaymentProvider`) with `mock` implementations enabled only when `APP_ENV=development` (startup check warns/rejects weak defaults in production).

## DEC-008: Windows-Friendly Docker & Local Workspace Policy
- **Context**: Repository resides strictly inside `D:\Antigravity\Projects\skillbridge-ai` and runs on Windows 11 with Docker Desktop + Node 24 + Python 3.13.
- **Decision**: All project files, venvs, caches, ML artifacts, screenshots, and reports remain strictly inside `D:\Antigravity\Projects\skillbridge-ai` (and session brain artifacts dir).
