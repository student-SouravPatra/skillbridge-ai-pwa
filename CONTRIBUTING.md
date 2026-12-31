# Contributing to SkillBridge AI

Contributions of code, translations, trade-specific lessons, accessibility audits, and safety test cases are warmly welcome!

## Development Setup
```bash
git clone https://github.com/student-SouravPatra/skillbridge-ai-pwa.git
cd skillbridge-ai
cp .env.example .env
make setup   # or run backend/frontend commands below manually
```

- **Full stack (Docker Compose)**: `docker compose up -d --build`
- **API locally (no Docker)**:
  ```bash
  cd apps/api
  python -m venv .venv
  # Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
  pip install -e ".[dev]"
  python -m app.db.seed
  uvicorn app.main:app --reload --port 8000
  ```
- **Web locally (Node 22)**:
  ```bash
  cd apps/web
  npm install
  npm run dev
  ```

## Branching & Commit Style
- Branch from `main`: `feat/<topic>`, `fix/<topic>`, `docs/<topic>`, `i18n/<lang>`.
- Use **Conventional Commits**: `feat(api): ...`, `feat(web): ...`, `feat(ml): ...`, `feat(content): ...`, `fix(web): ...`, `docs: ...`, `test: ...`, `ci: ...`.

## Adding a New Language (4 Config Steps)
1. Add the locale entry to `packages/language-config/languages.json` and `apps/web/src/i18n/config.ts`.
2. Copy `apps/web/messages/en.json` to `apps/web/messages/<code>.json` and translate all keys.
3. Add the locale row to `LANGUAGES_DATA` in `apps/api/app/db/seed_data.py` (and optional concept-bridge keywords in `apps/api/app/ai/embeddings.py`).
4. Add `<code>` to `matcher` in `apps/web/src/middleware.ts`.

## Review & Safety Rules
- Never commit `.env`, API keys, voice recordings, raw user data, or large model binaries.
- Never make a paid service mandatory for core learning features.
- AI-drafted lesson content must always go through `in_review` and human approval before publishing.
- Run `make lint` and `make test` before opening a PR.
