.PHONY: setup up down logs lint test smoke api-types migrate seed train ingest evaluate benchmark

ingest:
	docker compose run --rm api uv run --frozen python -m careerlens.ingest

.PHONY: occupations
occupations:
	cd backend && python -m uv run --locked python scripts/occupations.py

train:
	cd backend && python -m uv run --locked python -m careerlens.train --fetch
	docker compose run --rm api uv run --frozen python -m careerlens.index_roles

evaluate:
	cd backend && python -m uv run --locked python -m careerlens.evaluate

benchmark:
	cd backend && python -m uv run --locked python scripts/benchmark_phase10.py

migrate:
	docker compose run --rm api uv run --frozen alembic upgrade head

seed:
	docker compose run --rm api uv run --frozen python -m careerlens.seed

setup:
	python scripts/check_environment.py
	python -m uv sync --project backend --locked --all-groups
	npm ci --prefix frontend

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs --tail=100

lint:
	cd backend && python -m uv run --locked ruff check src tests
	cd backend && python -m uv run --locked mypy src/careerlens
	npm run lint --prefix frontend
	npm run typecheck --prefix frontend

test:
	cd backend && python -m uv run --locked pytest
	npm run typecheck --prefix frontend

smoke:
	python scripts/smoke.py

api-types:
	cd backend && python -m uv run --locked python scripts/export_api.py
	npm run generate:api-types --prefix frontend
