# Contributing to SkillBridge AI

Thank you for helping make AI-era skills accessible across India!

## Local Setup

### Option A: Full Stack with Docker Compose (Recommended)
```bash
cp .env.example .env
docker compose up -d --build
```
- Frontend: `http://localhost:3000`
- Backend OpenAPI Docs: `http://localhost:8000/docs`

### Option B: Fast Local Backend (Python venv + SQLite)
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -e ".[dev]"
python -m app.db.seed
uvicorn app.main:app --reload --port 8000
```

## Adding a New Language (Config-Driven)
1. Add one entry to `LANGUAGES` in `frontend/src/i18n/config.ts` (`code`, `nativeName`, `englishName`, `script`, `speechLocale`, `enabled: true`).
2. Copy `frontend/messages/en.json` to `frontend/messages/<code>.json` and translate UI strings.
3. Add a matching entry to `LANGUAGES_DATA` in `backend/app/db/seed_data.py` and optionally add localized concept terms in `backend/app/ai/embeddings.py`.
4. Add `<code>` to the matcher in `frontend/src/middleware.ts`.

## Quality Checks
- Backend lint & tests: `cd backend && ruff check app tests && pytest --cov=app`
- ML checks: `python ml/eval_bkt.py && python ml/eval_rag.py && python ml/train_job_matcher.py && python ml/eval_bias.py`
- Frontend checks: `cd frontend && npm run lint && npm run typecheck && npm run build && npm run bundle:check`
- E2E checks: `cd frontend && npx playwright test`

## Demo Rules
- No paid dependency may be required for the core experience.
- Never commit `.env` or real secrets.
- Every AI-authored lesson draft must remain in `in_review` until approved by a human reviewer.
