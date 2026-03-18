.PHONY: install install-dev run-edge run-cloud run-dashboard test lint download-models

install:
	pip install -e .

install-dev:
	pip install -e ".[dev]"

run-edge:
	python -m edge.main

run-cloud:
	python -m cloud.main

test:
	pytest tests/ -v

lint:
	ruff check .
	ruff format --check .

format:
	ruff format .

download-models:
	bash scripts/download_models.sh

test-mic:
	python scripts/test_microphone.py
