.PHONY: run test

run:
	python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt && .venv/bin/pytest -v && .venv/bin/python -m src.main

test:
	.venv/bin/pytest -v
