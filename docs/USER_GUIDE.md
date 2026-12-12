# Local Setup and User Guide

## Requirements

- Python 3.11 or 3.12.
- Internet access for the first official NYC Open Data download.
- No paid API key is required.

## Installation and launch

From the project directory in PowerShell:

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

To re-download after reviewing the generated sample and manifest, use `python -m civicsense.ingest --force`. This replaces only the generated sample output; it does not alter the upstream dataset. To use a smaller/faster sample, pass `--rows-per-quarter 500 --open-rows 500`.

## Pages

- **Executive dashboard:** describes the loaded sample, resolved/outcome-unknown counts, benchmark rate, temporal volume, and resolution duration.
- **Complaint explorer:** search the sample by request ID and filter problem or borough. Addresses and precise coordinates are withheld.
- **Risk prioritization queue:** scores unresolved sampled requests with the saved model; scores are uncalibrated rankings, not probabilities or verified breaches. CSV export omits raw coordinates and resolution fields.
- **Case investigation:** inspect a request by ID, see whether the outcome is known, and request a local SHAP explanation.
- **Prediction studio:** submit creation-time category and calendar inputs to the fitted pipeline.
- **Batch prediction center:** validate a CSV (20 MiB and 100,000-row cap), fill omitted categorical inputs as Unknown, score in memory, and export a privacy-limited CSV.
- **Model evaluation:** review validation comparisons, the held-out temporal test metrics, confusion matrix, and ROC/precision-recall plots.
- **Reports center:** filter the loaded sample by creation date, borough, and complaint type; preview aggregate counts/rates and download a PDF or aggregate-only CSV. CSV includes the selected filters and group summaries, not request-level data, IDs, addresses, or coordinates. Groups with zero resolved outcomes show no benchmark rate.
- **Explainability lab:** calculate global permutation-SHAP importance on a sample of actual requests.
- **Urban intelligence map:** view NYC sample locations rounded to three decimal places; records outside NYC coordinate bounds are excluded.
- **Data quality:** inspect observed missingness, duplicates, types, rare categories, date validity, and IQR outliers.
- **Grounded analytics assistant:** ask from the supported local query set; unsupported questions receive guidance instead of invented numbers.

## Important interpretation

The target is closure more than 30 calendar days after request creation. It is a research benchmark, not an official NYC resolution SLA. The NYC `due_date` is an expected update date and is not used as the model target or a feature. Open requests are unknown outcomes. Model scores are not calibrated and must be reviewed by a person.

## Reproducibility and generated files

- Raw sample and `.metadata.json`: `data/raw/` (local and git-ignored).
- Fitted complete pipeline: `models/civicsense_pipeline.joblib`.
- Feature schema, version and metrics: `models/metadata/model_metadata.json`.
- Validation/test metrics and quality results: `reports/generated/`.
- EDA findings and interactive figures: `reports/generated/` and `reports/figures/`.

Run `pytest` and `ruff check .` from the activated environment after changes.
