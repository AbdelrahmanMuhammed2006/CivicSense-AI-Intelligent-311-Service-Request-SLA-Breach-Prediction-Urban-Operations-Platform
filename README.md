# CivicSense AI

**CivicSense AI — Intelligent 311 Service Request SLA-Breach Prediction & Urban Operations Platform** is a research prototype for exploring which NYC 311 requests may take longer than a 30-day resolution-time benchmark. It uses creation-time features, a saved scikit-learn pipeline, model explanations, and human-reviewed triage tools.

> **Research limitations:** 30 days is not an official NYC SLA. Model scores are uncalibrated rankings, open cases have unknown outcomes, and SHAP associations are not causal explanations. The application does not dispatch crews or alter city records.

## Master reports

- [University Project Report](docs/University_Project_Report.md) — problem, data provenance, leakage controls, methodology, evaluation, and system overview.
- [Team Complete Master Guide](docs/Team_Complete_Master_Guide.md) — setup, notebook, five-tab interface, code map, viva Q&A, and demo script.

## Run locally

Requires Python 3.11 or 3.12:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
streamlit run app.py
```

The bounded NYC Open Data sample and its acquisition manifest are in `data/raw/`. To reacquire data or retrain the model, use the commands and safeguards documented in the Team Master Guide. The executed notebook is `notebooks/CivicSense_AI_End_to_End_Pipeline.ipynb`.

The Streamlit interface and `mobile_web/index.html` provide the same five sections: Home, Priority Queue, Simulator, Analytics, and Guide & Viva. The project runs locally; no paid AI API or hosted municipal connection is required.

## Delivery artifacts

`CivicSense_AI_Final_Delivery.zip` contains the project source, bounded data sample, notebook, reports, screenshots, and run configuration. Regenerate the two HTML/PDF reports and archive with:

```powershell
python scripts/build_delivery.py
```

Public project materials intentionally do not publish student names, student IDs, or private submission files.
