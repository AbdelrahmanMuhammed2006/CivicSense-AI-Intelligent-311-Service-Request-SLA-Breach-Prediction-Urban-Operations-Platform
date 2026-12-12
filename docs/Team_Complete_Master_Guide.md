# CivicSense AI
## Team Complete Master Guide & Visual Manual

- **Product:** CivicSense AI — Intelligent 311 Service Request SLA-Breach Prediction & Urban Operations Platform
- **Idea:** 03 — 311 Service Request SLA-Breach Risk
- **Domain:** Smart Cities & Mobility
- **Public team credit:** CivicSense AI project team

> **Public-copy privacy note:** Student names and IDs are withheld as sensitive educational identifiers. Institution, faculty/course, instructor/TA, and group details are not reproduced here; no missing academic details are invented. Use the authorized academic submission materials for any required cover-page fields.

## 1. Project walkthrough, civic use case, data, and software sources

CivicSense AI is a local research prototype for asking whether information already available when an NYC 311 request is created can help order a human-review queue. It scores records with a saved ML pipeline, provides model explanations and support warnings, and lets analysts compare aggregate patterns. It is not connected to a city workflow and does not change or dispatch a case.

The target is a **project research benchmark**: among valid resolved cases, a breach is a closure strictly more than 30 elapsed calendar days after creation. That is not an official NYC SLA. Open records are right-censored and their eventual outcomes are unknown. The model score is uncalibrated; SHAP is associational, not causal.

### Dataset source and local path

- **Publisher:** NYC Open Data.
- **Dataset:** 311 Service Requests from 2020 to Present, ID `erm2-nwe9`.
- **Dataset URL:** <https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9>
- **API metadata:** <https://dev.socrata.com/foundry/data.cityofnewyork.us/erm2-nwe9>
- **Bundled CSV:** `data/raw/nyc_311_sample.csv`
- **Manifest:** `data/raw/nyc_311_sample.metadata.json`
- **Size/cohort:** 53,000 acquired rows; 49,623 valid resolved outcomes and 3,377 open/right-censored outcomes.

The CSV is a bounded deterministic sample, not the complete city dataset and not a random representative sample. The local bundle includes the data needed to inspect and reproduce the project workflow; consult NYC Open Data's current terms before redistribution beyond this project.

### Model and data boundaries

The saved artifact is `models/civicsense_pipeline.joblib`, a fitted scikit-learn pipeline with `ColumnTransformer` and `HistGradientBoostingClassifier`. Its nine model inputs are four time features (`created_hour`, `created_weekday`, `created_month`, `created_is_weekend`) and five intake categories (`agency`, `complaint_type`, `borough`, `location_type`, `open_data_channel_type`). Closure date, status, resolution text, `due_date`, elapsed duration, identifiers, precise coordinates, and other non-approved fields are excluded from model inputs.

### Main software sources

| Software | Use | Official reference |
|---|---|---|
| Python | Application and ML runtime | <https://www.python.org/> |
| Pandas / NumPy | Data transformations and analysis | <https://pandas.pydata.org/> · <https://numpy.org/> |
| scikit-learn / joblib | Fitted pipeline, evaluation, serialization | <https://scikit-learn.org/> · <https://joblib.readthedocs.io/> |
| SHAP | Model attribution | <https://shap.readthedocs.io/> |
| Streamlit | Interactive local application | <https://docs.streamlit.io/> |
| Plotly / PyDeck | Charts and spatial visualization | <https://plotly.com/python/> · <https://deckgl.readthedocs.io/> |
| Jupyter / nbformat | Notebook and reproducibility | <https://jupyter.org/> · <https://nbformat.readthedocs.io/> |
| pytest / Ruff | Tests and static checks | <https://docs.pytest.org/> · <https://docs.astral.sh/ruff/> |
| ReportLab / Mistune | Styled PDF and Markdown-to-HTML generation | <https://www.reportlab.com/docs/reportlab-userguide.pdf> · <https://mistune.lepture.com/> |

## 2. Notebook guide: eight sections and four execution environments

The executed notebook is `notebooks/CivicSense_AI_End_to_End_Pipeline.ipynb`. It uses the project dataset and saved pipeline and is organized into eight ML engineering sections:

1. Problem formulation, municipal context, and pre-registered success criteria.
2. Data ingestion, schema contract, and creation-time leakage firewall.
3. Quality audit, missingness, and outlier diagnostics without blind row deletion.
4. Evidence-driven exploratory data analysis.
5. Timestamp-grouped chronological model training and validation.
6. Candidate comparison, held-out evaluation, threshold selection, and calibration diagnostics.
7. SHAP explanation and reason-code interpretation.
8. Governance, limitations, reproducibility, and future validation.

Each analytical section follows the defense rubric: **What / Why / Output / Interpretation / Benefit / Limitations**. Run notebook cells top-to-bottom; do not treat the notebook as a substitute for an official SLA definition or deployment review.

### VS Code

1. Open the repository root in VS Code and select a Python 3.11 or 3.12 interpreter.
2. Create and activate the environment:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

3. Open `notebooks/CivicSense_AI_End_to_End_Pipeline.ipynb`, choose the `.venv` kernel, and use **Run All**.

### JupyterLab

```powershell
python -m pip install -r requirements.txt
python -m jupyter lab
```

Open the notebook from the project root, choose the project environment kernel, and run all cells.

### Classic Jupyter Notebook

```powershell
python -m pip install -r requirements.txt
python -m jupyter notebook
```

Open `notebooks/CivicSense_AI_End_to_End_Pipeline.ipynb` and select **Kernel → Restart & Run All**.

### Google Colab

The repository includes the bounded CSV. Clone the public repository into a Colab runtime and install its requirements:

```python
!git clone https://github.com/AbdelrahmanMuhammed2006/CivicSense-AI-Intelligent-311-Service-Request-SLA-Breach-Prediction-Urban-Operations-Platform.git
%cd CivicSense-AI-Intelligent-311-Service-Request-SLA-Breach-Prediction-Urban-Operations-Platform
!pip install -r requirements.txt
```

Upload/open `notebooks/CivicSense_AI_End_to_End_Pipeline.ipynb`, set the working directory to the cloned repository root, and run all cells. Cloud runtime package versions can differ; record any version or reproducibility deviation rather than silently changing the evidence.

## 3. Five-tab screen-by-screen and button-by-button manual

Screenshots below were captured from the running Streamlit app, not fabricated mockups.

### Tab 1 — Home & Project Overview

![Home and Project Overview](../reports/ui_screenshots/01_home_overview.png)

| Control or panel | What it does | Python backend |
|---|---|---|
| New Here? guide | Explains the five-step workflow and scientific limits. | `src/civicsense/ui.py:render_hero_command_banner` |
| Total tickets / historical benchmark / F1 and PR-AUC / highest-delay borough | Summarizes the filtered local sample and saved evaluation evidence. | `app.py` dashboard; `src/civicsense.data`; `reports/generated/model_metrics.json` |
| Portfolio signals and charts | Shows resolved coverage, open outcomes, volume, duration, and borough summaries. | `src/civicsense.data:clean_records`; Plotly calls in `app.py` |
| Pipeline flow | Traces intake through the creation-time firewall, fitted pipeline, SHAP, and human review. | Plotly Sankey in `app.py`; feature contract in `src/civicsense/config.py` |
| Quick-action cards | Open the triage queue, ticket simulator, or visual analytics tab. | `app.py:_go_to_section` |
| Scientific integrity notice | Describes the benchmark, calibration, censoring, causality, and human-review boundaries. | `src/civicsense/ui.py:render_hero_command_banner` |

### Global sidebar controls

| Control | Behavior | Backend |
|---|---|---|
| Balanced / Surge / Strict presets | Set the review threshold to 0.50 / 0.30 / 0.70. | `app.py` session state |
| Risk alert threshold slider | Changes a raw-score operating point; it does not retrain or calibrate the model. | `src/civicsense.predict:compute_prediction_telemetry`; `app.py` |
| NYC borough filter | Filters the currently visible sample and downstream screens. | `app.py` dataframe filter |

### Tab 2 — Priority Triage Queue

![Priority Triage Queue](../reports/ui_screenshots/02_triage_queue.png)

| Button or control | What it does | Backend |
|---|---|---|
| Load Standard NYC 311 Sample | Scores the currently open sampled requests using the saved pipeline. | `src/civicsense.predict:predict_requests` |
| Simulate Weekend Surge Load | Builds a visibly labeled 100-row what-if scenario from sampled intake records and shifts the time to Saturday at 21:00; it is not operational evidence. | `app.py`; `src/civicsense.data:make_features` |
| Filter Critical Risk Only (≥75%) | Loads open cases and shows scores at or above the fixed 0.75 critical display cutoff. | `src/civicsense.predict:compute_prediction_telemetry` |
| Natural-language supervisor command | Parses supported borough, complaint, risk, time, and weekend filters. | `src/civicsense.assistant:parse_natural_language_triage_query` |
| Borough filter | Narrows the current scored queue. | `app.py` |
| Crew capacity slider | Counts rows within the selected review capacity; it does not estimate prevented breaches. | `app.py` |
| SHAP reason-code button | Computes the three leading local SHAP contributions for up to ten top-scored rows. | `src/civicsense.explainability:shap_explanations`, `local_shap_reasons` |
| Inspect a queued request | Displays sampled intake facts and training-support warnings. | `src/civicsense.predict:check_input_ood_flags` |
| Export visible queue | Downloads the filtered queue as CSV. | `app.py` |
| Download human-review plan | Downloads a Markdown plan with review capacity and required human verification. | `app.py` |
| Upload a custom CSV batch | Validates `created_date` and permitted intake fields; returns scored CSV. | `src/civicsense.batch:validate_batch`, `prediction_export` |

### Tab 3 — Ticket Risk Simulator

![Ticket Risk Simulator](../reports/ui_screenshots/03_ticket_simulator.png)

| Button or control | What it does | Backend |
|---|---|---|
| Bronx Late-Night Heating Crisis | Preselects a Bronx heat scenario with late-night creation time. | `app.py` scenario preset |
| Manhattan Midday Routine Inquiry | Preselects a Manhattan midday scenario. | `app.py` scenario preset |
| Queens Saturday Night Noise Surge | Preselects a Queens Saturday-night scenario. | `app.py` scenario preset |
| Staten Island Borderline Infrastructure Case | Preselects a Staten Island street-light scenario. | `app.py` scenario preset |
| Borough / complaint / agency / location / channel / date / hour | Creates a hypothetical creation-time record and scores it with the unchanged pipeline. | `src.civicsense.data:make_features`; `src.civicsense.predict:predict_requests` |
| Estimate research-benchmark risk | Runs the saved model and displays its raw, uncalibrated score. | `src.civicsense.predict:predict_requests` |
| Gauge and threshold marker | Displays score on a 0–100 raw-score scale and the active threshold; not a calibrated probability. | Plotly Indicator in `app.py` |
| Compare a different hypothetical intake record | Compares changed hour/borough values as model sensitivity, not an intervention effect. | `src.civicsense.predict:predict_requests` |
| Show local SHAP reasons and briefing | Renders positive/negative SHAP contributions and a deterministic supervisor briefing. | `src.civicsense.explainability:shap_explanations`, `local_shap_reasons`; `src.civicsense.assistant:generate_triage_briefing` |
| Investigate a Sample Ticket subview | Looks up a record in the local sample and displays its outcome state and score. | `app.py`; `src.civicsense.predict:predict_requests` |

### Tab 4 — Visual Analytics

![Visual Analytics and SHAP](../reports/ui_screenshots/04_analytics_shap.png)

The four analytic view pills are:

1. **Global Risk Drivers:** click **Compute real global SHAP values**, then use the top-K control and dependence selectors. The explanations use the fitted model and actual sample rows; they describe model behavior, not causes. Backend: `src/civicsense.explainability:shap_explanations`, `global_shap_importance`.
2. **NYC Map & Peak Hours:** switch between the 3D rounded-cell terrain and point map; inspect the weekday-by-hour benchmark heatmap and category volume/rate plot. Coordinates are range-checked and rounded for display. Backend: `src.civicsense.ui:build_urban_terrain`, data/plot logic in `app.py`.
3. **Borough Fairness:** compare borough/agency support, recall, precision, macro F1, false-alarm rate, observed benchmark rate, and predicted-review rate. The view is descriptive, not a fairness certification. Backend: held-out scores in `app.py`, `src.civicsense.train`.
4. **Threshold & Cost:** adjust the global threshold and illustrative review/missed-case costs; inspect confusion matrix, recall, false alarms, workload, ROC/PR, calibration diagnostics, and distribution drift. Savings are hypothetical, not measured. Drift uses training-reference PSI and categorical TVD. Backend: `src.civicsense.drift:monitor_drift`; `src.civicsense.train`; `app.py`.

### Tab 5 — Complete Guide

![Complete Guide and Viva](../reports/ui_screenshots/05_guide_viva.png)

| View/control | What it contains | Backend/source |
|---|---|---|
| Dataset & Notebook | Exact local paths, Windows and POSIX run commands, and links to the executed notebook. | `app.py`; `notebooks/CivicSense_AI_End_to_End_Pipeline.ipynb` |
| Screen-to-Code Map | Maps the five screens and global controls to their Python modules. | `app.py` |
| Team Master Guide | Opens and downloads this complete manual. | `docs/Team_Complete_Master_Guide.md` |
| Data Dictionary | Shows the nine allowed features, fitted categories, and leakage firewall. | `src.civicsense.config`; `src.civicsense.data`; saved pipeline |
| Reports | Creates aggregate-only filtered PDF and CSV summaries. | `src.civicsense.reporting:summarize_filtered_requests`, `aggregate_report_csv`, `generate_report_pdf` |
| 40-Question Viva Search | Search question/answer text and expand each answer. | `docs/Team_Complete_Master_Guide.md` |
| 6-Point Defense Rubric | What / Why / Output / Interpretation / Benefit / Limitations. | `app.py` |
| 5-Minute Demo | Timed walkthrough and role-based speaking plan. | `docs/Team_Complete_Master_Guide.md` |
| Ask CivicSense | Answers supported analytics questions from local sample evidence; no hosted LLM call. | `src.civicsense.assistant:answer_question` |
| Team & Credits | Public project attribution without individual student identifiers. | `src.civicsense.config:TEAM_METADATA`; `src.civicsense.ui:render_team_credits` |

## 4. High-level file-by-file code map

This is an architectural guide, not line-by-line commentary. Inputs, outputs, and the system role are summarized for every maintained application, package, script, notebook, and test file.

### Application and configuration

| File | Role and data flow |
|---|---|
| `app.py` | Loads local source rows and the saved model; handles five-tab navigation, controls, queue scoring, scenario comparison, charts, reporting, and study material. Calls package functions instead of reimplementing training. |
| `src/civicsense/__init__.py` | Declares the package and its version metadata. |
| `src/civicsense/config.py` | Centralizes data/model/report paths, dataset identifiers, target threshold, nine feature names, forbidden columns, and public-safe project attribution. |
| `src/civicsense/ui.py` | Defines five-tab navigation labels, shared visual components, theme injection, chart styling, and rounded-cell terrain aggregation. |
| `assets/command_center.css` | Responsive visual system, typography, navigation, cards, and controls for the Streamlit app. |
| `.streamlit/config.toml` | Streamlit theme defaults. |
| `requirements.txt` / `pyproject.toml` | Dependency ranges, package metadata, and pytest/Ruff settings. |
| `.gitignore` / `.gitattributes` / `.env.example` | Environment and OS artifact handling, text/binary conventions, and safe variable-name examples. |
| `run_app.bat` / `run_app.sh` / `Makefile` | Local launch and common task shortcuts for Windows, POSIX shells, and Make. |

### `src/civicsense/` package

| File | Inputs and outputs / responsibility |
|---|---|
| `config.py` | Shared project paths, source fields, allowed feature schema, leakage exclusions, and target threshold. |
| `ingest.py` | Reads the official Socrata API in bounded windows; writes the local CSV and provenance manifest. |
| `data.py` | Validates/cleans source records, constructs resolved-case labels, preserves open-case censoring, derives features, and summarizes data quality. |
| `train.py` | Builds the preprocessing/model pipeline, splits chronologically with tied timestamps grouped, selects from validation evidence, evaluates the final holdout, and saves artifacts/metrics. |
| `predict.py` | Loads the fitted artifact, validates inference inputs, scores requests, computes raw-score telemetry, and emits training-support warnings. |
| `batch.py` | Validates bounded CSV batches and creates constrained prediction exports. |
| `explainability.py` | Computes permutation-SHAP, summarizes global/local attributions, and refuses unsupported operational counterfactual claims. |
| `assistant.py` | Deterministic local question answering, natural-language triage filters, and human-review briefing. |
| `drift.py` | Numeric PSI, categorical total-variation distance, and descriptive shift severity against training-only reference data. |
| `reporting.py` | Applies validated filters and creates aggregate-only CSV/PDF reports. |

### Scripts and notebook

| File | Role |
|---|---|
| `scripts/run_eda.py` | Reproduces descriptive analysis from the local data and writes structured summaries/figures. |
| `scripts/run_shap_report.py` | Computes saved-model global/local SHAP evidence and report figures. |
| `scripts/build_drift_reference.py` | Generates training-partition-only numeric/categorical drift and support references. |
| `scripts/build_notebook.py` | Generates the eight-section executable ML notebook from maintained project logic. |
| `scripts/build_delivery.py` | Converts the two Markdown master reports to styled HTML/PDF, then builds and integrity-checks the delivery ZIP. It does not rerun tests. |
| `notebooks/CivicSense_AI_End_to_End_Pipeline.ipynb` | Executed, top-to-bottom research workflow with the six-point rubric and real-data/model evidence. |

### Tests

| File | What it verifies |
|---|---|
| `tests/test_data.py` | Target boundary, creation-time schema, invalid/duplicate dates, missingness, and censoring behavior. |
| `tests/test_model.py` | Pipeline inference, serialization, unseen categories, chronological partitions, and tied timestamps. |
| `tests/test_explainability.py` | SHAP value/feature alignment and governance-safe counterfactual behavior. |
| `tests/test_batch.py` | Input schema validation, unknown categories, batch size, and export fields. |
| `tests/test_assistant.py` | Grounded aggregate answers, supported query parsing, and unknown-outcome handling. |
| `tests/test_reporting.py` | Aggregate report filters, outcomes, CSV schema, range validation, and PDF output. |
| `tests/test_ui.py` | Rounded terrain aggregation and invalid-input handling. |
| `tests/test_v2_intelligence.py` | Telemetry, OOD support, natural-language parser, briefing caveats, PSI, and TVD. |

### Model, report, and evidence artifacts

| Path | Purpose |
|---|---|
| `models/civicsense_pipeline.joblib` | Saved fitted preprocessing plus estimator; authoritative inference artifact. |
| `models/metadata/model_metadata.json` | Schema, split, threshold, estimator, and evaluation provenance. |
| `models/metadata/ood_reference_stats.json` | Training-only category/joint-support reference for OOD flags. |
| `models/metadata/drift_reference.json` | Training-only baseline distributions for PSI/TVD. |
| `reports/generated/model_metrics.json` | Candidate, validation, and held-out metric evidence. |
| `reports/generated/eda_summary.json`, `data_quality.json`, `shap_summary.json` | Structured analysis artifacts used by the app and reports. |
| `reports/generated/pdf_figures/` | Static model, SHAP, borough, complaint, and diagnostic figures. |
| `reports/ui_screenshots/` | Five real local application screenshots embedded in the two reports. |
| `reports/University_Project_Report.html/.pdf` | Styled renderings of the academic report. |
| `reports/Team_Complete_Master_Guide.html/.pdf` | Styled renderings of this guide. |
| `CivicSense_AI_Final_Delivery.zip` | Reproducible project handoff including the bounded dataset and required source/evidence files. |

## 5. Viva defense kit

The public report includes 40 searchable, evidence-based questions. Read each answer with the data dictionary and model card content in mind; do not overclaim beyond the stored evidence.

### Project framing

### Q01 — What is CivicSense AI?
It is a local research prototype that uses creation-time information to rank NYC 311 requests for human review, with explanations and monitoring.

### Q02 — What is the academic idea?
Idea 03, “311 Service Request SLA-Breach Risk,” in the Smart Cities & Mobility domain.

### Q03 — What problem does the project study?
Whether intake-time attributes provide useful ranking signals for historical resolution times, helping a reviewer prioritize investigation.

### Q04 — Who is the intended user?
Academic reviewers and service-operations analysts; the app is not integrated with a city system.

### Q05 — Why is this more than a classifier?
It includes acquisition, censoring-aware labels, a feature firewall, chronological validation, SHAP, queue workflows, monitoring, documentation, and tests.

### Data and target

### Q06 — What is the dataset source?
NYC Open Data’s 311 Service Requests from 2020 to Present, dataset ID `erm2-nwe9`.

### Q07 — How large is the acquired sample?
53,000 records: 49,623 resolved and 3,377 open/right-censored cases.

### Q08 — Is the sample representative of all NYC requests?
That is not established. It is a deterministic bounded sample, not a random citywide census.

### Q09 — How is `sla_breach` defined?
For a valid resolved request, it is 1 if closure is strictly more than 30 calendar days after creation, otherwise 0.

### Q10 — Is 30 days an official NYC SLA?
No. It is a transparent project benchmark, not an official citywide or category-specific deadline.

### Q11 — Why is `due_date` excluded?
It represents an expected update date in the source metadata, not a verified resolution deadline.

### Q12 — What happens to open requests?
They are right-censored: their eventual closure time is unknown. They are excluded from supervised labels, not labeled as non-breaches.

### Q13 — What are the nine model features?
Creation hour, weekday, month, weekend indicator, agency, complaint type, borough, location type, and intake channel.

### Q14 — How is the prediction-time boundary enforced?
The shared feature builder derives time fields from creation date and checks the ordered nine-field feature contract.

### Q15 — Which fields are blocked from the model?
Closure/status/resolution fields, due date, duration, identifiers, coordinates, ZIP codes, and non-approved descriptive fields.

### Data preparation and modeling

### Q16 — How are missing values handled?
The cleaning and preprocessing pipeline handles missing/unknown inputs explicitly, while quality reporting distinguishes missing values and unknown outcomes.

### Q17 — Are long valid durations deleted?
No. They are inspected and retained unless the source record is invalid; unusual valid cases may be operationally important.

### Q18 — Why use chronological splits?
They simulate learning from earlier requests and evaluating on later requests, reducing future-to-past leakage.

### Q19 — Why group identical timestamps?
Requests with identical creation timestamps remain together so tied records do not cross partition boundaries.

### Q20 — What estimator is saved?
`HistGradientBoostingClassifier` inside a fitted scikit-learn preprocessing/model `Pipeline`.

### Q21 — Why save the complete pipeline?
It preserves fitted preprocessing, category vocabularies, and the estimator so inference follows the same feature transformations as training.

### Q22 — How were candidate models compared?
The project compares a majority baseline and several classifier candidates, selects on validation evidence, and reserves the later test period.

### Q23 — Why report average precision?
It summarizes precision-recall ranking and is informative when the positive class is relatively uncommon.

### Q24 — Why report ROC-AUC as well?
It describes ranking discrimination across false-positive rates and complements precision/recall at an operating threshold.

### Q25 — Why use F1?
F1 summarizes precision and recall at a selected threshold; it does not encode operational costs by itself.

### Q26 — How was the threshold selected?
The reported 0.2983 threshold was selected on validation data, not tuned on the held-out test.

### Q27 — What are the held-out results?
On 7,443 later-period rows: average precision 0.6009, ROC-AUC 0.9592, F1 0.5408, and macro F1 0.7578.

### Q28 — What is the held-out confusion matrix?
TN=6,879, FP=187, FN=168, TP=209 at the validation-selected threshold.

### Q29 — Are displayed scores calibrated probabilities?
No. The saved model is not calibrated; its outputs are raw scores used for ranking and threshold analysis.

### Q30 — Why report Brier score and ECE?
They are diagnostics of the current output, not proof of calibration. The report labels them accordingly.

### Explainability and governance

### Q31 — What does SHAP explain?
It attributes changes in the fitted model output to input features relative to a background sample.

### Q32 — Does positive SHAP prove a cause of delay?
No. It shows an association in this fitted model, not a causal mechanism or action effect.

### Q33 — What is a local reason code?
A leading per-case SHAP contributor that helps a reviewer inspect model behavior and intake context.

### Q34 — Does the system prescribe dispatch interventions?
No. There are no recorded treatments or causal outcomes, so it refuses to estimate operational risk reduction.

### Q35 — What does an OOD warning mean?
The input contains unseen or sparse categories relative to training support; it is a review cue, not an anomaly probability.

### Q36 — How is drift measured?
Numeric features and scores use fixed-bin PSI; categorical distributions use total variation distance against training-only references.

### Q37 — Does critical drift prove the model is failing?
No. It signals a distribution shift under descriptive thresholds; it does not prove accuracy decline or mandate retraining.

### Q38 — Is the borough audit a fairness certification?
No. It is descriptive, with support counts and error rates; case mix and operational capacity may differ.

### Q39 — How does the project limit privacy exposure?
The model omits identifiers and precise location from its feature contract, reports aggregate statistics, and public project materials omit student educational identifiers.

### Q40 — Is the supervisor assistant a hosted generative model?
No. It is deterministic local parsing and analytics; it requires no API key and does not call an LLM.

## 6. Five-minute live demo and role matrix

| Time | Screen and action | Talking point |
|---|---|---|
| 0:00–0:35 | Home, project objective, and KPI strip | Define Idea 03 and emphasize that 30 days is a research benchmark, not an official SLA. |
| 0:35–1:15 | Dataset & Notebook guide | Explain the 53,000-row bounded sample, right-censoring, and creation-time feature firewall. |
| 1:15–2:00 | Priority Triage Queue | Load the standard sample, explain uncalibrated ranking, and show that human review capacity is not “breaches prevented.” |
| 2:00–2:45 | Ticket Risk Simulator | Select one preset, score it, show the threshold gauge, and explain SHAP association versus causation. |
| 2:45–3:35 | Visual Analytics | Compare held-out metrics and one borough chart; discuss support and threshold trade-offs. |
| 3:35–4:20 | Drift / calibration | Explain PSI/TVD and why Brier/ECE do not make the saved score calibrated. |
| 4:20–5:00 | Viva guide and conclusion | State limitations, future operational evidence needs, and the decision-support boundary. |

### Speaking roles

The public version uses roles rather than individual names. Assign confirmed presenters privately; do not add student IDs to slides or screenshots.

| Presenter role | Responsibility | Evidence |
|---|---|---|
| Presenter 1 — Product and operations | Introduce the municipal problem, user, and human-review boundary. | Home and queue |
| Presenter 2 — Data and methodology | Explain data source, target, censoring, leakage firewall, and time split. | Dataset guide and notebook |
| Presenter 3 — Machine learning | Explain model, candidate comparison, threshold, and holdout metrics. | Analytics and model evidence |
| Presenter 4 — Explainability and governance | Explain SHAP, OOD/drift, fairness caveats, and lack of causal intervention data. | Simulator and analytics |
| Presenter 5 — Quality and documentation | Show reproducibility, tests, and future validation needs. | Guide and repository map |

If the live team has fewer presenters, combine roles while preserving all five responsibilities.
