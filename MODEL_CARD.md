# SkillBridge AI — Model Card

One section per ML/AI component, covering training data, measured evaluation metrics, fairness audits, limitations, and known failure modes.

---

## 1. Skill-to-Job Matching Re-Ranker (`gbdt-reranker-v1`)

- **Location**: `ml/train_job_matcher.py`, `apps/api/app/ai/job_matcher.py`, `ml/artifacts/job_matcher_gbdt.joblib` (217 KB)
- **Architecture**: Two-stage retrieval (384-d embedding cosine similarity) + `HistGradientBoostingClassifier` (`max_iter=120`, `max_depth=4`, `learning_rate=0.07`). Pre-warmed in FastAPI `lifespan` via `warm_job_matcher()`.
- **Training Data**: **Explicitly synthetic** dataset (`n=3,600`, 75/25 stratified split, seed `2026`). **Not trained on real-world hiring records.**
- **Features (7 non-protected)**: `skill_overlap`, `avg_mastery_on_req`, `embedding_sim`, `city_match`, `state_or_remote`, `mode_gap`, `verified_cred_ratio`.
- **Excluded Protected Attributes**: Gender, language identity, region identity, caste/religion, and age are strictly excluded from model features.
- **Measured Metrics (`n=900` holdout)**:
  - ROC-AUC: **`0.9687`** · F1: **`0.9337`** · Precision: **`0.9316`** · Recall: **`0.9358`**
- **Fairness & Bias Audit (`ml/eval_bias.py`, 80% Disparate Impact rule)**:
  - Gender (`woman`, `man`, `nonbinary_or_undisclosed`): DI **`0.9098`**, EO gap **`0.0456`** — PASS
  - Language (`en`, `hi`, `ta`, `te`, `bn`, `mr`): DI **`0.8372`**, EO gap **`0.0968`** — PASS
  - Region (`north`, `south`, `west`, `east`): DI **`0.8784`**, EO gap **`0.0694`** — PASS
- **Known Failure Modes**:
  - Real-world hiring pools may encode historical disparities even without protected columns (proxy correlations via city/trade); must be re-trained and re-audited on consented real outcomes before live deployment.
  - Sparse profiles (zero completed lessons) produce low-confidence exploration rankings.
- **Oversight**: Every recommendation includes a plain-language rationale (`"Matched because..."`) and an appeal endpoint (`POST /api/v1/jobs/applications/{id}/appeal`).

---

## 2. Multilingual RAG Retriever (`local-multilingual-hash-v1`)

- **Location**: `apps/api/app/ai/embeddings.py`, `apps/api/app/ai/rag.py`, `ml/eval_rag.py`
- **Architecture**: Zero-weight 384-d deterministic vectorization combining Unicode word tokens, character 3-grams, and curated cross-lingual concept bridges across `en`, `hi`, `ta`, `te`, `bn`, `mr`. Swappable to `intfloat/multilingual-e5-small` via `EMBEDDING_PROVIDER=sentence_transformers`.
- **Measured Metrics (12-query gold set across `en`, `hi`, `ta`)**:
  - Recall@3: **`1.000`** · MRR: **`1.000`** · Avg latency: **`53.69 ms`** (local SQLite scan)
- **Failure Modes**:
  - Synonyms or colloquial transliterations outside the concept bridge dictionary can fall below `RAG_MIN_SIMILARITY` (`0.14`) and trigger a safe `"I don't know"` refusal (false negative, safe failure).
  - Gold set currently has 12 queries; expand to 100+ queries across all 6 languages including Telugu, Bengali, and Marathi before production scaling.

---

## 3. Tutor LLM Gateway (`skillbridge-grounded-local-v1` / optional Ollama / optional Hosted)

- **Location**: `apps/api/app/ai/llm_gateway.py`
- **Default**: Deterministic RAG-grounded synthesizer that emits structured cited steps strictly from retrieved lesson chunks with zero external API calls.
- **Optional Upgrades**: Self-hosted `ollama` (`qwen2.5:3b` / `gemma2:2b`) or `hosted_openai_compat` strictly gated behind `ENABLE_HOSTED_LLM=true`.
- **Failure Modes**:
  - `grounded_local` prioritizes safety over conversational flexibility and cannot answer open-ended follow-ups beyond the lesson corpus.
  - Open-source small LLMs can still paraphrase inaccurately on Indic scripts; always keep citation enforcement and `"I don't know"` fallback enabled.

---

## 4. Adaptive Knowledge Tracing (`BKT v1` + `SM-2`)

- **Location**: `apps/api/app/ai/bkt.py`, `ml/eval_bkt.py`
- **Parameters**: `p_init=0.20`, `p_learn=0.18`, `p_guess=0.25`, `p_slip=0.10`.
- **Measured Sanity Checks**:
  - Consecutive correct mastery curve: `0.20 → 0.5684 → 0.8572 → 0.9637 → 0.9915 → 0.995`
  - Single post-mastery slip: `0.995 → 0.9702`
- **Failure Modes**: Assumes skill independence (does not learn cross-skill transfer). See [ADR-004](docs/adr/004-knowledge-tracing-bkt-to-dkt.md) for the DKT upgrade path. Always preserves manual mode override.

---

## 5. Speech Adapters (STT / TTS) & Scam Checker

- **Speech (`apps/api/app/ai/speech.py`)**: Browser Web Speech API runs client-side with zero downloads; server adapters support optional `faster-whisper` (`tiny`/`small`) and `Piper` TTS ephemerally (no audio retained by default). Accuracy on noisy budget-phone mics and regional dialects varies significantly; text input is always available alongside voice.
- **Scam Checker (`apps/api/app/ai/scam_checker.py`)**: Rule-based pattern analyzer targeting UPI PIN-to-receive, OTP theft, KYC threats, AnyDesk/APK traps, fake lottery, shortened links, electricity-bill scams, and Telegram task scams. **Limitation**: New scam scripts not matching known signals can score `safe` — never treat a `safe` badge as a financial guarantee.
