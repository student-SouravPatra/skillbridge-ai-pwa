# SkillBridge AI — Model Card

## 1. Skill-to-Job Matching Re-Ranker (`gbdt-reranker-v1`)

- **Purpose**: Re-rank local Indian gigs, apprenticeships, part-time, and freelance opportunities for a learner based on practiced/verified skills and location/remote alignment, producing plain-language explanations (`"Matched because..."`).
- **Algorithm**: Two-stage retrieval (384-d embedding cosine similarity) + `HistGradientBoostingClassifier` (`max_iter=120`, `max_depth=4`, `learning_rate=0.07`).
- **Training Data Disclosure**: Trained on a reproducible **synthetic dataset** (`ml/train_job_matcher.py`, `n=3,600`, 75/25 stratified split, seed `2026`). **It is NOT trained on real-world hiring records.** Re-train and re-audit on consented, anonymized real outcomes before production hiring decisions.
- **Model Features (7 non-protected features)**:
  1. `skill_overlap`
  2. `avg_mastery_on_req`
  3. `embedding_sim`
  4. `city_match`
  5. `state_or_remote`
  6. `mode_gap`
  7. `verified_cred_ratio`
- **Excluded Protected Attributes**: Gender, language identity bias, caste/religion, age, and region identity are **strictly excluded** from model features.

### Measured Evaluation Metrics (Holdout `n=900`)

| Metric | Value |
|---|---|
| ROC-AUC | **0.9687** |
| F1 Score | **0.9337** |
| Precision | **0.9316** |
| Recall | **0.9358** |

### Fairness & Bias Audit (`ml/eval_bias.py`)

Evaluated using the 80% Disparate Impact rule and Equal Opportunity (TPR) gap across protected groups generated independently in the synthetic holdout split:

| Dimension | Disparate Impact Ratio | Equal Opportunity Gap | 80% Rule |
|---|---|---|---|
| **Gender** (`woman`, `man`, `nonbinary_or_undisclosed`) | **0.9098** | **0.0456** | PASS |
| **Language** (`en`, `hi`, `ta`, `te`, `bn`, `mr`) | **0.8372** | **0.0968** | PASS |
| **Region** (`north`, `south`, `west`, `east`) | **0.8784** | **0.0694** | PASS |

### Human Oversight & Recourse
- Every recommendation includes an explicit plain-language rationale.
- Learners can appeal any application or credential decision (`POST /jobs/applications/{id}/appeal`, `POST /passport/credentials/{id}/appeal`).
- Model versions are recorded in `audit_logs` on every AI response.

---

## 2. Multilingual RAG Retrieval (`local-multilingual-hash-v1`)

- **Default Mode**: Zero-weight 384-d deterministic vectorization combining Unicode word tokens, character 3-grams, and curated cross-lingual concept bridges across `en`, `hi`, `ta`, `te`, `bn`, `mr`.
- **Optional Upgrade**: `intfloat/multilingual-e5-small` via `EMBEDDING_PROVIDER=sentence_transformers`.
- **Gold-Set Evaluation (`ml/eval_rag.py`, 12 multilingual queries)**:
  - **Recall@3**: **1.000 (100%)**
  - **MRR**: **1.000**
  - **Average Retrieval Latency**: **53.69 ms** (local SQLite scan; sub-15 ms with `pgvector` HNSW index in Postgres)
- **Hallucination Guard**: Queries with top cosine similarity below `RAG_MIN_SIMILARITY` (`0.14`) return an explicit localized `"I don't know based on the available SkillBridge lessons"` refusal with zero fabricated advice.

---

## 3. Adaptive Learning (`Bayesian Knowledge Tracing v1`)

- **Parameters**: `p_init=0.20`, `p_learn=0.18`, `p_guess=0.25`, `p_slip=0.10`.
- **Sanity Evaluation (`ml/eval_bkt.py`)**:
  - Mastery trajectory on consecutive correct answers: `0.20 → 0.5684 → 0.8572 → 0.9637 → 0.9915 → 0.995`
  - Post-mastery single slip resilience: `0.995 → 0.9702` (does not penalize accidental mis-taps harshly)
  - Mode transition suggestions always preserve **manual user override**.
- **DKT Upgrade Path**: Interface documented in `ARCHITECTURE.md` to swap in PyTorch GRU/Transformer Deep Knowledge Tracing once large consented datasets exist.

---

## 4. Safety & Limitations
- Prompt-injection patterns, abusive/fraud-enabling terms, and PII patterns (phone, Aadhaar-like 12-digit, PAN, email, UPI handles, OTPs) are detected/redacted across tutor and logging flows.
- Default `GroundedLocalProvider` prioritizes safety, determinism, and zero hallucination over open-ended conversational flair. Self-hosted Ollama/vLLM enables richer dialog while keeping the exact same RAG citation guard.
