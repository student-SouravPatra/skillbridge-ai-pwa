# SkillBridge AI — Architecture

## High-Level System Diagram

```mermaid
flowchart TB
  subgraph Client["Low-End Android / Browser PWA"]
    UI["Next.js 15 App Router (RSC)\nTailwind v4 • 6 Languages (next-intl)"]
    SW["Service Worker (public/sw.js)\nCache-First Static • SWR Lessons\nDedicated Pack Cache • Offline Fallback"]
    IDB["Dexie IndexedDB\nlessonPacks • lessons • quizzes\nattemptsOutbox • completedLessonsOutbox"]
    VOICE["Voice Layer\nWeb Speech API (zero download)\nOptional Ephemeral Whisper/Piper"]
    LOCALLLM["Optional On-Device LLM\nWebLLM / Transformers.js (opt-in)"]
  end

  subgraph Server["Docker Compose Services"]
    API["FastAPI Backend\nJWT + Refresh Rotation • RBAC\nRate Limiter • Security Headers"]
    PG[("PostgreSQL 16 + pgvector\n24 Tables + 384-d Embeddings")]
    RD[("Redis 7\nRate Limit • Broker • Cache")]
    WK["Celery Worker\nRAG Re-index • Quiet-Hours Dispatch"]
  end

  subgraph AI["Pluggable AI/ML Modules"]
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

## Offline-First Sync & Conflict Resolution

```mermaid
sequenceDiagram
  participant User
  participant PWA as PWA + Dexie IDB
  participant API as FastAPI /sync/push
  participant DB as PostgreSQL

  User->>PWA: Download pack (size shown upfront)
  PWA->>API: GET /lessons/packs/{slug}/download
  API-->>PWA: JSON bundle (lessons + quizzes + Opus audio refs)
  PWA->>PWA: Save in Dexie + Service Worker PACK_CACHE
  Note over User,PWA: Network drops (Offline Mode)
  User->>PWA: Answer quiz & complete lesson
  PWA->>PWA: Queue in attemptsOutbox (unique client_id) & completedLessonsOutbox
  Note over PWA,API: Signal returns (Online)
  PWA->>API: POST /sync/push (attempts, completed_lesson_ids, profile_fields)
  API->>DB: Deduplicate attempts by client_id (idempotent)
  API->>DB: Union-merge completed lesson IDs + recompute BKT mastery
  API->>DB: Per-field LWW merge on profile using version_map timestamps
  API-->>PWA: Sync summary + any issued Skill Passport codes
  PWA->>PWA: Clear synced outbox entries
```

## Upgrade Paths

1. **Knowledge Tracing (BKT → DKT)**: Currently uses standard 4-parameter Bayesian Knowledge Tracing (`p_init`, `p_learn`, `p_guess`, `p_slip`) for interpretability and zero GPU cost. Once anonymized learner sequences exceed ~50,000 interaction steps, swap `app/ai/bkt.py` behind the same `(p_known, skill_id, is_correct)` interface for a lightweight PyTorch GRU/Transformer Deep Knowledge Tracing (DKT) model.
2. **Credential Signatures (HMAC-SHA256 → Ed25519)**: `app/services/passport.py` stores `key_id` on every credential so HMAC-SHA256 can rotate seamlessly to asymmetric Ed25519 / W3C Verifiable Credentials with a public `/.well-known/jwks.json` endpoint.
3. **Embeddings (Zero-Weight Concept Bridge → `multilingual-e5-small`)**: Flip `EMBEDDING_PROVIDER=sentence_transformers` to upgrade from deterministic 384-d Unicode + concept-bridge vectors to dense multilingual transformer embeddings stored in the same `vector(384)` `pgvector` column.
4. **LLM Gateway**: Flip `LLM_PROVIDER=ollama` (`qwen2.5:3b` / `gemma2:2b`) for self-hosted open-source tutoring, or `ENABLE_HOSTED_LLM=true` behind explicit flag for optional hosted endpoints.
5. **Federated / On-Device Personalization (P2 Design)**: Learner interaction preferences (pace, preferred example trade, audio speed) remain inside client Dexie storage; future federated averaging updates only differentially-private gradient deltas (never raw transcripts or demographics) over Wi-Fi opt-in.
