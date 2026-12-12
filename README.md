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

## Complete guide

The single maintained project manual covers the application, AI and model, data acquisition, sources, architecture, setup for Windows/macOS/Linux, workflows, tests, privacy, troubleshooting, and limitations:

- [Complete project guide (PDF)](docs/CivicSense_AI_Complete_Guide.pdf)
- [Complete project guide source (Markdown)](docs/CivicSense_AI_Complete_Guide.md)

The [NYC 311 source dataset](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9) is acquired as a bounded local sample. Raw records and the final ZIP are excluded from Git. Regenerate verification evidence, the guide PDF, and local delivery ZIP with `python scripts/build_delivery.py`.

The project is not hosted; no public demo website is available. See the complete guide before using the model or distributing the private local submission archive.
