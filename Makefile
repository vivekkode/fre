.PHONY: install dev test lint typecheck seed train evaluate run docker-up docker-down fmt

install:
	pip install -r requirements-dev.txt
	pip install -e .

seed:
	python scripts/seed_db.py --stores 3 --days 540

train:
	python scripts/train.py --from-db --holdout-days 60

evaluate:
	python scripts/evaluate.py

run:
	uvicorn freshcast.main:app --reload --app-dir src

test:
	pytest -q

lint:
	ruff check src tests scripts

fmt:
	ruff format src tests scripts

typecheck:
	mypy src

docker-up:
	docker compose up --build

docker-down:
	docker compose down -v
