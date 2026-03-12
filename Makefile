.PHONY: up down logs test lint format migrate seed-demo run-evals

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f api

test:
	docker compose exec api pytest -q

lint:
	docker compose exec api ruff check .

format:
	docker compose exec api ruff format .

migrate:
	docker compose exec api alembic upgrade head

seed-demo:
	docker compose exec api python -m app.scripts.ingest_folder

run-evals:
	docker compose exec api python -m app.scripts.run_evals
