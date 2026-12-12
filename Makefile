PYTHON ?= python
VENV_PYTHON = .venv/bin/python
ifeq ($(OS),Windows_NT)
VENV_PYTHON = .venv/Scripts/python.exe
endif

.PHONY: install data train app test lint notebook delivery

install:
	$(PYTHON) -m venv .venv
	$(VENV_PYTHON) -m pip install -e . -r requirements.txt

data:
	$(VENV_PYTHON) -m civicsense.ingest

train:
	$(VENV_PYTHON) -m civicsense.train

app:
	$(VENV_PYTHON) -m streamlit run app.py

test:
	$(VENV_PYTHON) -m pytest -q

lint:
	$(VENV_PYTHON) -m ruff check .

notebook:
	$(VENV_PYTHON) scripts/build_notebook.py --execute

delivery:
	$(VENV_PYTHON) scripts/build_delivery.py
