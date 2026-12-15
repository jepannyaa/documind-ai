.PHONY: install dev api web test lint format migrate docker-up docker-down docker-build clean

install:            ## install backend + frontend dependencies
	cd apps/api && uv sync --all-extras
	cd apps/web && npm install

api:                ## run backend dev server
	cd apps/api && uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

worker:             ## run celery worker (EXECUTION_MODE=celery)
	cd apps/api && uv run celery -A app.workers.celery_app worker --loglevel=info

web:                ## run frontend dev server
	cd apps/web && npm run dev

test:               ## run backend tests
	cd apps/api && uv run pytest -q

lint:               ## run ruff on backend
	cd apps/api && uv run ruff check app tests

format:             ## format backend code
	cd apps/api && uv run ruff format app tests

migrate:            ## create/apply database tables
	cd apps/api && uv run python -m app.core.db_init

docker-up:          ## start postgres, redis, api, web
	docker compose up -d --build

docker-down:        ## stop everything
	docker compose down

clean:              ## remove caches
	find . -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null; true
