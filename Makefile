.PHONY: install test check

PYTHON ?= python3.12
VENV_PYTHON := .venv/bin/python

install:
	$(PYTHON) -m venv .venv
	$(VENV_PYTHON) -m pip install -r requirements.txt

test:
	$(VENV_PYTHON) tools/run_tests.py

check: test
	$(VENV_PYTHON) tools/check_repo.py
