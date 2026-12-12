# CivicSense AI — Project Overview, Technology Stack, and Sources

## Project identity

**Product:** CivicSense AI
**Full title:** CivicSense AI — Intelligent 311 Service Request SLA-Breach Prediction & Urban Operations Platform
**Academic idea:** Idea 03 — 311 Service Request SLA-Breach Risk
**Category/domain:** Advanced / Featured · Smart Cities & Mobility
**Task:** Supervised binary classification with human-reviewed prioritization support

CivicSense AI is a local research prototype that uses attributes available when an NYC 311 request is created to rank resolved-case analogues against a transparent 30-calendar-day closure benchmark. Its intended users are academic reviewers and service-operations analysts. The product does not create, change, close, or dispatch a city case.

## Problem, target, and intended use

The positive class is a valid resolved request whose closure timestamp is strictly more than 30 elapsed calendar days after its creation timestamp. A closure within 30 days is negative. Open requests are right-censored: their eventual resolution time is unknown, so they are excluded from supervised labels and are never treated as successful outcomes.

The 30-day target is a project research convention, **not an official NYC SLA**. The source's `due_date` describes an expected update date and is not interpreted as a resolution deadline. Predictions are uncalibrated model scores for ranking, not verified breach probabilities, guarantees, eligibility decisions, or automatic dispatch instructions.

## Dataset provenance and acquisition

- **Publisher/source:** NYC Open Data, 311 Service Requests from 2020 to Present.
- **Dataset identifier:** `erm2-nwe9`.
- **Dataset page:** [NYC Open Data dataset](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9).
- **API metadata:** [Socrata dataset documentation](https://dev.socrata.com/foundry/data.cityofnewyork.us/erm2-nwe9).
- **Acquisition code:** `src/civicsense/ingest.py`.
- **Local manifest:** `data/raw/nyc_311_sample.metadata.json` (local/raw data is not included in public releases).
- **Acquired sample:** 53,000 rows, deterministically capped with recent creation-time slices across 2020–2024 and a separate recent open-case slice. The sample is not random and is not citywide-representative.
- **Supervised rows:** 49,623 resolved rows with valid outcomes; 3,377 open/right-censored records were retained for monitoring but excluded from supervised target labels.
- **Redistribution:** Raw request data is excluded from GitHub and the public delivery archive. Review the dataset publisher's current terms before any redistribution.

No separate SRS or additional grading rubric was present in the accessible project sources. Course, university/faculty, supervisor, and teaching-assistant fields were not located in the repository. They are intentionally not invented. Exact student roster details are confined to the ignored local `private_submission/` materials and must not be copied to public artifacts.

## Creation-time feature contract and leakage firewall

The saved pipeline expects these nine fields in this order:

1. Numeric: `created_hour`, `created_weekday`, `created_month`, `created_is_weekend`.
2. Categorical: `agency`, `complaint_type`, `borough`, `location_type`, `open_data_channel_type`.

The fitted artifact contains 17 agency, 175 complaint-type, 7 borough, 91 location-type, and 4 intake-channel category levels; the exact fitted vocabularies remain in the serialized preprocessing pipeline and are viewable in the app's Data Dictionary workspace. Infrequent categories are grouped by the fitted encoder.

The feature builder derives time fields only from `created_date`. It excludes request identifiers, coordinates, ZIP codes, `due_date`, `closed_date`, status, resolution/update text, elapsed duration, and target fields. Training, prediction, batch scoring, and the notebook share the same contract.

## Model, validation, and measured evidence

The saved complete sklearn `Pipeline` uses a fitted `ColumnTransformer` and `HistGradientBoostingClassifier`. Data preparation and preprocessing are fitted after a timestamp-grouped chronological split. Candidate selection and the F1 threshold use validation data; the final test partition is later in time and held out.

| Held-out chronological test evidence | Value |
|---|---:|
| Test rows | 7,443 |
| Average precision (PR-AUC) | 0.6009 |
| ROC-AUC | 0.9592 |
| F1 at validation-selected threshold | 0.5408 |
| Validation-selected threshold | 0.2983 |
| Brier diagnostic | 0.02965 |
| Expected calibration error diagnostic | 0.0060 |

These are sample-specific results, not external replication. Brier and reliability diagnostics do not mean the fitted output is calibrated. The model was not calibrated; score entropy is not displayed as calibrated uncertainty or epistemic uncertainty.

## System architecture

```text
NYC Open Data source
  -> bounded local acquisition and manifest
  -> cleaning, right-censor-aware target, creation-time feature firewall
  -> chronological train / validation / test partitions
  -> fitted preprocessing + classifier pipeline
  -> batch and case scoring with explicit uncalibrated-score labels
  -> permutation-SHAP attributions, local support warnings, and human-review queue
  -> aggregate reporting, drift diagnostics, documentation, and offline mobile companion
```

The Streamlit application keeps the existing local workflows and groups them into ten primary workspaces. Deterministic assistant functions need no API key or network call. The mobile companion is a self-contained static HTML page. No hosted LLM, external database, or live municipal integration is configured.

## Technology stack

| Area | Technology |
|---|---|
| Runtime | Python 3.12 |
| Data handling | pandas, NumPy |
| ML and metrics | scikit-learn, joblib |
| Explainability | SHAP permutation explainer |
| Interactive UI | Streamlit, Plotly, PyDeck |
| Reports | ReportLab, HTML, Markdown |
| Notebook | Jupyter, nbformat, nbconvert, ipykernel |
| QA | pytest, Ruff, Streamlit AppTest |
| Mobile companion | Offline-capable HTML/CSS/JavaScript; no external runtime dependencies |

The supported version ranges are declared in `requirements.txt`; environment-specific resolved package versions are not treated as model-quality evidence.

## Drift, OOD, and causal guardrails

`src/civicsense/drift.py` compares incoming numeric distributions with fixed training-reference bins using PSI and compares categorical distributions with total variation distance. The reference profile is generated from the chronological training period only. PSI bands are descriptive monitoring triggers; categorical TVD is reported separately and is not judged using PSI cutoffs. Shift does not prove model decay or mandate retraining.

Category and joint-support flags warn about unseen or sparse intake values relative to the training partition. They are not calibrated anomaly probabilities. There are no intervention/treatment fields or causal design in the dataset; the counterfactual API returns a governance notice instead of inventing an operational risk-reduction card.

## Privacy and responsible use

- No exact team names or student IDs appear in this public overview, public report, mobile page, or public ZIP.
- The private academic report is generated locally from `private_submission/team_information.md` and is excluded from the public archive.
- No request identifiers, exact addresses, or raw data are added to aggregate public report outputs.
- Scores, SHAP values, and drift diagnostics are research aids for human review only.
- No official service deadline, causal intervention effect, fairness guarantee, or production performance is claimed.

## Primary references

- [NYC Open Data: 311 Service Requests from 2020 to Present](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9)
- [Socrata API documentation for dataset `erm2-nwe9`](https://dev.socrata.com/foundry/data.cityofnewyork.us/erm2-nwe9)
- [scikit-learn user guide](https://scikit-learn.org/stable/user_guide.html)
- [SHAP documentation](https://shap.readthedocs.io/)
- [Streamlit documentation](https://docs.streamlit.io/)
- [Plotly Python documentation](https://plotly.com/python/)
