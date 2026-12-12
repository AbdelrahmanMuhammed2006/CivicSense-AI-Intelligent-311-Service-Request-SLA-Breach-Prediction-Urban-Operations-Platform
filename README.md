# CivicSense AI

**CivicSense AI — Intelligent 311 Service Request SLA-Breach Prediction & Urban Operations Platform** is a local research prototype that uses real NYC Open Data and creation-time features to study whether a resolved request takes more than 30 calendar days to close.

> The 30-day threshold is a research benchmark, not an official NYC SLA. Scores are uncalibrated rankings; open requests remain outcome-unknown. This is human-reviewed decision support, not an automated city service.

## Run locally

Requires Python 3.11 or 3.12, Git, and internet access for initial data acquisition:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
python -m civicsense.ingest
python -m civicsense.train
streamlit run app.py
```

Open the local Streamlit URL printed in the terminal (normally `http://localhost:8501`). The app and its grounded analytics assistant run locally; no paid AI API is required.

On Windows, `run_app.bat` creates/uses `.venv`, installs the declared dependencies, and starts the app when the local sample and saved model are present. On macOS/Linux, run `sh run_app.sh`. Neither launcher silently downloads the dataset or retrains/overwrites the saved model; follow the printed ingestion/training commands if those local artifacts are absent.

## Complete guide

The single maintained project manual covers the application, AI and model, data acquisition, sources, architecture, setup for Windows/macOS/Linux, workflows, tests, privacy, troubleshooting, and limitations:

- [Complete project guide (PDF)](docs/CivicSense_AI_Complete_Guide.pdf)
- [Complete project guide source (Markdown)](docs/CivicSense_AI_Complete_Guide.md)

The [NYC 311 source dataset](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9) is acquired as a bounded local sample. Raw records and private submission files are excluded from Git; the rebuilt public-safe delivery ZIP is tracked with the final release. Regenerate verification evidence, the guide PDF, public report, and sanitized ZIP with `python scripts/build_delivery.py`.

The project is not hosted; no public demo website is available. See the complete guide before using the model or distributing the private local submission archive.

## Research, governance, and viva materials

- [Project, technology stack, and provenance](docs/PROJECT_OVERVIEW_TECH_STACK_AND_SOURCES.md)
- [Data dictionary and leakage firewall](docs/DATA_DICTIONARY.md)
- [Model card](docs/MODEL_CARD.md)
- [File-by-file architecture encyclopedia](docs/FILE_BY_FILE_CODEBASE_ENCYCLOPEDIA.md)
- [University project report](docs/UNIVERSITY_PROJECT_FINAL_REPORT.md) and its generated public HTML/PDF in `reports/`
- [45-question viva guide](docs/VIVA_DEFENSE_MASTER_GUIDE.md)
- [Five-minute viva demo and team-role matrix](docs/VIVA_LIVE_DEMO_SCRIPT.md)
- [Executed end-to-end notebook](notebooks/CivicSense_AI_End_to_End_Pipeline.ipynb)
- [Offline mobile companion](mobile_web/index.html)

The public report and delivery archive are redacted. The local private report and private roster remain excluded from GitHub and from the public ZIP. Scores are uncalibrated; open-case outcomes are unknown; SHAP does not establish causality; and the benchmark is not an official SLA.
