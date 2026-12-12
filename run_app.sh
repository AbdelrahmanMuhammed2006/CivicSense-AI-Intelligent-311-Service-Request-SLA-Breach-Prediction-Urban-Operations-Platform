#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"
command -v "$PYTHON" >/dev/null 2>&1 || {
  echo "Python 3.11 or newer is required (set PYTHON to its executable)." >&2
  exit 1
}

if [ ! -x ".venv/bin/python" ]; then
  "$PYTHON" -m venv .venv
fi

".venv/bin/python" -m pip install -r requirements.txt

if [ ! -f "data/raw/nyc_311_sample.csv" ]; then
  echo "Local sample is missing. Run: .venv/bin/python -m civicsense.ingest" >&2
  exit 1
fi
if [ ! -f "models/civicsense_pipeline.joblib" ]; then
  echo "Saved model is missing. Run: .venv/bin/python -m civicsense.train" >&2
  exit 1
fi

export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
exec ".venv/bin/python" -m streamlit run app.py
