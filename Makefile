PY := .venv/bin/python
.PHONY: setup check test eval run bot
setup:
	python3 -m venv .venv
	$(PY) -m pip install -q --upgrade pip
	$(PY) -m pip install -q -e '.[dev]'
	git config core.hooksPath .githooks
check:
	$(PY) scripts/check_private.py
	$(PY) -m ruff check .
	$(PY) -m mypy faisla evals
	$(PY) -m pytest -q
test:
	$(PY) -m pytest -q
eval:
	$(PY) -m evals.run --extractor rules
	$(PY) -m evals.attack
run:
	$(PY) -m uvicorn faisla.app:app --reload
bot:
	set -a; . ./.env; set +a; $(PY) -m faisla.telegram
