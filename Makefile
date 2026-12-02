PYTHON ?= python3.12
VENV := .venv
BIN := $(VENV)/bin

.PHONY: install fetch process refresh boundaries run test lint format

install:
	$(PYTHON) -m venv $(VENV)
	$(BIN)/pip install --upgrade pip
	$(BIN)/pip install -e ".[dev]"

fetch:
	$(BIN)/python -m pipeline.fetch

process:
	$(BIN)/python -m pipeline.build

refresh: fetch process

boundaries:
	$(BIN)/python -m pipeline.boundaries

run:
	$(BIN)/streamlit run dashboard/app.py

test:
	$(BIN)/pytest

lint:
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .

format:
	$(BIN)/ruff format .
	$(BIN)/ruff check --fix .
