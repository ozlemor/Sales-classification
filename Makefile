.PHONY: install train test lint format build docs serve-docs serve precommit docker-up docker-down

install:
	poetry install --with dev,docs

train:
	poetry run python -m scripts.train_model

test:
	poetry run pytest --cov=src.sales_processing --cov-fail-under=80

lint:
	poetry run ruff check src app scripts tests
	poetry run ruff format --check src app scripts tests

format:
	poetry run ruff check --fix src app scripts tests
	poetry run ruff format src app scripts tests

build:
	poetry build

docs:
	poetry run sphinx-build -b html -W docs docs/_build/html

serve-docs: docs
	poetry run python -m http.server 8001 --bind 127.0.0.1 --directory docs/_build/html

serve:
	poetry run python -m uvicorn app.main:app --reload

precommit:
	poetry run pre-commit run --all-files

docker-up: train
	docker compose up --build

docker-down:
	docker compose down
