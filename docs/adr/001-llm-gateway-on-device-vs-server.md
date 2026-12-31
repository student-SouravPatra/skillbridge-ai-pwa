# ADR-001: Pluggable LLM Gateway (On-Device / Local Grounded vs. Server LLM)

- **Status**: Accepted
- **Date**: 2026-12-31

## Context
SkillBridge AI targets learners on cheap Android phones and weak networks while enforcing a free-core, zero-mandatory-paid-API constraint. Some deployments run with no internet or zero GPU budget; others have self-hosted Ollama/vLLM or optional hosted APIs.

## Decision
Introduce an abstract `LLMProvider` interface (`apps/api/app/ai/llm_gateway.py`) with three swappable backends selected strictly via `.env`:
1. `grounded_local` (default): Zero-key deterministic RAG-grounded synthesizer that cites retrieved lesson chunks and never hallucinates outside the corpus.
2. `ollama`: Open-source self-hosted streaming inference (e.g., `qwen2.5:3b` / `gemma2:2b`).
3. `hosted_openai_compat`: Strictly opt-in behind `ENABLE_HOSTED_LLM=true` + API key.
On the client, WebLLM / Transformers.js downloads are strictly opt-in and lazy-loaded so initial JS stays `< 150 KB` gzipped.

## Consequences
- **Positive**: Zero cost to run core experience; clean swap to richer open-source/hosted models; consistent safety and citation enforcement across providers.
- **Negative**: Default `grounded_local` gives structured cited guides rather than free-form open-domain chat.
