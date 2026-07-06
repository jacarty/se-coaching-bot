.PHONY: help install test lint fmt

help:  ## list targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  %-9s %s\n", $$1, $$2}'

install:  ## sync deps (incl. dev group)
	uv sync --group dev

test:  ## run the test suite
	uv run pytest

lint:  ## ruff check + format check
	uv run ruff check .
	uv run ruff format --check .

fmt:  ## apply ruff autofix + formatting
	uv run ruff check --fix .
	uv run ruff format .
