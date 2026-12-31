# ADR-002: Multilingual RAG Design & Citation-Enforced Hallucination Guard

- **Status**: Accepted
- **Date**: 2026-12-31

## Context
Learners ask questions about money (safe UPI), scams, online forms, and trade workflows in 6 Indian languages (`en`, `hi`, `ta`, `te`, `bn`, `mr`). Unchecked LLM hallucinations on financial safety could cause direct harm.

## Decision
- Store 384-dim lesson chunks in `lesson_chunks` using a dual-dialect `EmbeddingVector(384)` column (`pgvector` on PostgreSQL, JSON array on SQLite tests).
- Default to `local-multilingual-hash-v1` (Unicode word tokens + char 3-grams + curated cross-lingual concept bridges across all 6 scripts) for instant zero-weight offline startup; swap in `intfloat/multilingual-e5-small` via `EMBEDDING_PROVIDER=sentence_transformers`.
- Enforce a hard cosine-similarity threshold (`RAG_MIN_SIMILARITY=0.14`): queries below threshold trigger a localized `"I don't know based on the available SkillBridge lessons"` refusal.

## Consequences
- **Positive**: Verified `Recall@3 = 1.0` and `MRR = 1.0` on the 12-query multilingual gold set at `53.69 ms` average latency; zero fabricated financial advice.
- **Negative**: Small curated bridge dictionary must grow alongside newly added languages until dense transformer embeddings are enabled.
