# Corpus, Dataset & Model Licenses

Every lesson corpus, dataset, and optional model used or referenced by SkillBridge AI is documented below.

| Asset | Source | License | Status in Repo |
|---|---|---|---|
| SkillBridge lesson text & quiz bank (45 lessons, 54 quizzes) | Original project-authored seed data (`apps/api/app/db/seed_data.py`) | MIT License (original content; recommend CC BY-SA 4.0 review before community corpus scaling) | Included |
| 6 UI translation bundles (`en`, `hi`, `ta`, `te`, `bn`, `mr`) | Original project-authored strings (`apps/web/messages/*.json`) | MIT License | Included |
| Job matcher training set (`ml/train_job_matcher.py`) | **Synthetic** generated dataset (`n=3,600`, seed `2026`) | MIT License | Script included; `.npz` holdout split included (135 KB) |
| Job matcher GBDT weights (`ml/artifacts/job_matcher_gbdt.joblib`) | Trained by `ml/train_job_matcher.py` using `scikit-learn` (`BSD-3-Clause`) | MIT License | Included (217 KB reproducible artifact) |
| Default embeddings (`local-multilingual-hash-v1`) | Deterministic Unicode n-gram + concept-bridge code (`apps/api/app/ai/embeddings.py`) | MIT License | Zero external weights |
| Optional embeddings (`intfloat/multilingual-e5-small`) | Hugging Face / Microsoft | MIT License | Not committed — download via `ml/download_models.py` |
| Optional STT (`faster-whisper` tiny/small) | OpenAI Whisper / SYSTRAN | MIT License | Not committed — download via `ml/download_models.py` |
| Optional TTS (`Piper`) | Rhasspy Piper (per-voice model cards vary) | MIT (engine); check individual voice license | Not committed — download via `infra/scripts/download_models.*` |
| Optional local LLM (`Qwen2.5-3B-Instruct` via Ollama) | Alibaba / Qwen | Apache 2.0 (verify exact model variant before commercial redistribution) | Not committed — pull via `ollama pull` |
| Optional local LLM (`Gemma 2 2B` via Ollama) | Google | Gemma Terms of Use | Not committed — pull via `ollama pull` |
| PWA PNG icons & social banner SVG/PNG | Generated locally via Python stdlib / Pillow | MIT License | Included in `apps/web/public/icons/` & `docs/assets/` |
