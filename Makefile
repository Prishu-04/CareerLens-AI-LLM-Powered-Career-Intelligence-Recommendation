.PHONY: setup up down logs lint test smoke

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

smoke:
	python scripts/smoke.py
