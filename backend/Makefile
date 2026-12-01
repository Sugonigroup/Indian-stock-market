.PHONY: install test lint run

install:
	python -m pip install -e ".[dev]"

test:
	pytest -q

lint:
	ruff check app tests

run:
	uvicorn app.main:app --host 127.0.0.1 --port 8000
