# CivicSense AI

**CivicSense AI — Intelligent 311 Service Request SLA-Breach Prediction & Urban Operations Platform** is a research and decision-support prototype for NYC 311 service requests. It uses only information available at request creation to estimate whether a resolved request will take more than a clearly labeled **30-calendar-day research benchmark** to close.

The benchmark is not an official NYC resolution SLA. The NYC Open Data `due_date` field describes when an agency is expected to update a request, not necessarily when it must be resolved. Open requests are not assigned a training outcome; their eventual outcome is unknown.

## Quick start

Use Python 3.11 or 3.12:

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

The ingestion command downloads a bounded, reproducible sample from the official NYC Open Data API. Raw data and fitted model artifacts are local outputs and are not committed by default. Training and the app require no paid API keys.

## Project structure

- `src/civicsense/`: data acquisition, cleaning, target construction, modeling, evaluation, prediction, and explanations.
- `src/civicsense/reporting.py`: filtered aggregate summaries and privacy-limited PDF/CSV reports.
- `app.py`: Streamlit operations dashboard, explorer, risk queue, prediction form, evaluation, and data-quality views.
- `tests/`: focused data, leakage, temporal split, and model tests.
- `docs/`: data provenance and methodology.
- `PROJECT_STATUS.md`, `TASKS.md`, `ROADMAP.md`, `DECISIONS.md`, `CHANGELOG.md`, `KNOWN_ISSUES.md`, `HANDOFF.md`: live project controls.

## Data and methodology

Dataset: [NYC 311 Service Requests from 2020 to Present](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9), dataset ID `erm2-nwe9`. The API selection is bounded by date windows and row limits. See [data provenance and methodology](docs/METHODOLOGY.md).

The supervised target is `1` when a valid closed request took **more than 30 calendar days** from creation to closure, and `0` when it closed within 30 days. This is a research benchmark, not an asserted agency SLA. Invalid date relationships and unresolved requests are excluded from supervised labels. Prediction features exclude closure, status, resolution, due-date, and identifying fields.

Model scores are prioritization signals, not calibrated probabilities unless calibration is explicitly evaluated and enabled. A human must review cases; the system does not determine agency performance or service entitlement.

## Current evaluation snapshot

The saved HistGradientBoosting pipeline was selected by validation average precision and evaluated on 7,443 chronologically held-out records. The test results are accuracy 0.952, precision 0.528, recall 0.554, F1 0.541, ROC AUC 0.959, and average precision 0.601. The threshold was selected on validation data. Scores are uncalibrated, and the sample is not citywide-representative.

## Submission documents

- [Project report](docs/submission/CivicSense_AI_Project_Report.pdf)
- [Code explanation](docs/submission/CivicSense_AI_Code_Explanation.pdf)
- [Setup and user guide](docs/submission/CivicSense_AI_Setup_and_User_Guide.pdf)
- [Testing report](docs/submission/CivicSense_AI_Testing_Report.pdf)
- [Academic compliance matrix](docs/submission/CivicSense_AI_Academic_Compliance.pdf)
- [Technology and methods](docs/submission/CivicSense_AI_Technology_and_Methods.pdf)
- [Live demo guide](docs/submission/CivicSense_AI_Demo_Guide.pdf)

The private report copy and team information are stored separately under the ignored `private_submission/` directory and only included in the local final-delivery ZIP.

## Development

```powershell
pip install -r requirements.txt
pytest
ruff check .
```

See `PROJECT_STATUS.md` and `HANDOFF.md` for current verified state and next actions.

## Academic deliverables

`docs/submission/` contains the generated public project report, code explanation, setup guide, testing report, academic compliance matrix, technology summary, and demo guide. The private report copy and team information are generated under the ignored `private_submission/` directory and included only in the local final-delivery ZIP. Raw source data, secrets, and the virtual environment are excluded from both Git and the ZIP.

Regenerate the reports and local ZIP with `python scripts/build_delivery.py`. This runs the automated test suite, Ruff, and the Streamlit page smoke test before producing deliverables.
