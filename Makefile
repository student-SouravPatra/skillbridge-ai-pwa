.PHONY: setup dev test lint demo download-models

setup:
	cp -n .env.example .env || true
	cd apps/api && python -m venv .venv && .venv/bin/pip install -e ".[dev]"
	cd apps/web && npm install

dev:
	docker compose up --build

demo:
	cd apps/api && .venv/bin/python -m app.db.seed && .venv/bin/uvicorn app.main:app --reload --port 8000

test:
	cd apps/api && APP_ENV=test .venv/bin/pytest -v
	python ml/eval_bkt.py
	python ml/eval_rag.py
	python ml/train_job_matcher.py
	python ml/eval_bias.py

lint:
	cd apps/api && .venv/bin/ruff check app tests
	cd apps/web && npm run lint && npm run typecheck

download-models:
	python ml/download_models.py
