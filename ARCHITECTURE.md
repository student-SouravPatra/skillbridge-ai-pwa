# SkillBridge AI — Architecture

> See also the 5 Architecture Decision Records in [`docs/adr/`](docs/adr/):
> [ADR-001 LLM Gateway](docs/adr/001-llm-gateway-on-device-vs-server.md) ·
> [ADR-002 Multilingual RAG](docs/adr/002-multilingual-rag-and-hallucination-guard.md) ·
> [ADR-003 Offline Sync](docs/adr/003-offline-first-sync-and-conflict-resolution.md) ·
> [ADR-004 Knowledge Tracing](docs/adr/004-knowledge-tracing-bkt-to-dkt.md) ·
> [ADR-005 Language Strategy](docs/adr/005-config-driven-language-strategy.md)

## System Context Diagram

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

## Voice Question → Retrieved Answer → Spoken Reply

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
    Safe-->>Web: Safe refusal SSE event (logged w/ redacted metadata)
  else Safe input
    API->>RAG: Embed query (384-d) & retrieve top-K lesson chunks
    RAG-->>API: Chunks + cosine scores
    alt Below RAG_MIN_SIMILARITY (0.14)
      API-->>Web: Localized "I don't know based on available lessons"
    else Grounded match
      API->>LLM: Stream step-by-step response using ONLY retrieved chunks
      LLM-->>Web: SSE tokens + source lesson citations + model_version
      API->>API: Write redacted AuditLog entry
    end
  end
  Web->>Speech: Read reply aloud (opt-in Speak button, local voice)
  Speech-->>Learner: Spoken reply in learner's language
```

## Offline Pack Sync & Conflict Resolution

```mermaid
sequenceDiagram
  participant User
  participant PWA as PWA + Dexie IDB
  participant API as FastAPI /sync/push
  participant DB as PostgreSQL

  User->>PWA: Download pack (size shown upfront)
  PWA->>API: GET /api/v1/lessons/packs/{slug}/download
  API-->>PWA: Bundle (lessons + quizzes + Opus audio refs)
  PWA->>PWA: Save in Dexie + Service Worker PACK_CACHE
  Note over User,PWA: Network drops (Offline Mode)
  User->>PWA: Take quiz & mark lesson complete
  PWA->>PWA: Queue in attemptsOutbox (unique client_id) & completedLessonsOutbox
  Note over PWA,API: Signal returns (Online)
  PWA->>API: POST /api/v1/sync/push
  API->>DB: Deduplicate attempts by client_id (idempotent)
  API->>DB: Union-merge completed lesson IDs + recompute BKT mastery
  API->>DB: Per-field LWW merge on profile using version_map timestamps
  API-->>PWA: Sync summary + any issued Skill Passport codes
  PWA->>PWA: Clear synced outbox entries
```

## Component Notes
- **Monorepo**: `/apps/web` (Next.js 15 PWA), `/apps/api` (FastAPI), `/ml` (training/evaluation scripts & downloaders), `/content` (lesson metadata & licenses), `/packages/language-config` (shared locale registry), `/infra` (load tests & helper scripts), `/docs` (ADRs & brand assets), `/tests` (suite index).
- **Dual-Dialect Vector Type**: `apps/api/app/models/types.py` defines `EmbeddingVector(384)` — native `pgvector` `vector(384)` on PostgreSQL and JSON float arrays on SQLite so unit tests and CI require zero external services.
- **Credential Signing**: SHA-256 canonical JSON payload digest + HMAC-SHA256 signature with `key_id` rotation metadata; interface supports asymmetric Ed25519 / W3C VC upgrade.
