# CivicSense AI
## Complete Project, Setup, Operations, and Technical Guide

**Product:** CivicSense AI — Intelligent 311 Service Request SLA-Breach Prediction & Urban Operations Platform

**Project idea:** Idea 03 — 311 Service Request SLA-Breach Risk

**Domain:** Smart Cities and Mobility

**Application:** Local Streamlit decision-support prototype
**Last verified:** 2026-12-12

> **Responsible-use notice:** The 30-calendar-day outcome is a research benchmark, not an official NYC service deadline. Model scores are uncalibrated rankings, not probabilities. This sample is capped and non-random. Open requests have unknown eventual outcomes. The application is for human-reviewed research, not automatic decisions or city-agency operations.

## 1. What this project does

CivicSense AI uses historical NYC 311 service requests to explore whether intake-time information can help identify resolved requests that took more than 30 calendar days to close. It combines a reproducible data workflow, a leakage-aware classification pipeline, local model explanations, and an interactive operations interface.

The application supports portfolio exploration, open-case research prioritization, single and batch scoring, aggregate reporting, model evaluation, and local natural-language analytics. All computations run locally after setup. It does not send records or questions to an external AI provider.

### Project evidence snapshot

| Item | Recorded evidence |
|---|---|
| Official source | NYC Open Data dataset `erm2-nwe9` |
| Retrieved sample | 53,000 records in a deterministic, bounded sample |
| Valid resolved outcomes | 49,623 |
| Open/right-censored outcomes | 3,377; their final outcome is unknown |
| Research target | Resolved more than 30 calendar days after creation |
| Selected model | HistGradientBoosting classifier in a scikit-learn pipeline |
| Chronological held-out test | 7,443 records |
| Test average precision / ROC AUC | 0.601 / 0.959 |
| Test precision / recall / F1 | 0.528 / 0.554 / 0.541 |
| Verification at release | 20 tests passed, Ruff passed, all 12 routes and primary interactions passed, 11-page guide PDF, 54-file ZIP integrity/privacy checks passed |

These are measurements from the recorded sample and training run, not guarantees about future data or citywide performance.

## 2. Application tour

The Streamlit sidebar groups the 12 work areas into Command, Predict & Evaluate, and Explore & Report. Numbered native buttons show the active page without radio-selection circles; keyboard focus is visible.

1. **Executive dashboard** — sample-level volume, outcome coverage, borough and time patterns, resolution durations, and descriptive portfolio signals. Category comparisons are shown only with adequate resolved support; they remain associations, not causes.
2. **Complaint explorer** — filter sampled source records by borough, complaint type, and request identifier. The visible table is capped, and precise addresses and coordinates are withheld.
3. **Risk prioritization queue** — score currently open sampled requests, filter and rank them for human review, and export the visible queue.
4. **Case investigation** — inspect an individual sampled case and its model score and local SHAP reasons without treating attributions as causes.
5. **Prediction studio** — submit creation-time case attributes to the saved pipeline.
6. **Batch prediction center** — validate a bounded CSV, report invalid rows, score accepted records, and download supported outputs.
7. **Model evaluation** — review chronological holdout metrics, confusion matrix, threshold, calibration diagnostics, and classification tradeoffs. Calibration diagnostics describe reliability; they do not convert scores into probabilities.
8. **Reports center** — filter by creation date, borough, and complaint type; inspect aggregate counts/rates; download PDF and aggregate-only CSV. No request IDs, addresses, or coordinates are included in these reports.
9. **Explainability lab** — view global and local model attribution calculated against actual sample records.
10. **Urban intelligence map** — switch between a rounded NYC point map and an interactive 3D closure-time terrain. The terrain aggregates resolved source records into coarsely rounded area/year cells, uses median days to closure for height and the descriptive 30-day benchmark rate for color, omits cells below minimum support, and can animate across creation years. Records outside NYC coordinate bounds are excluded.
11. **Data quality** — inspect missingness, duplicate handling, unresolved outcomes, invalid dates, and sample composition.
12. **Grounded analytics assistant** — ask supported natural-language questions about local sample counts, borough/category volume, the research benchmark, resolution time, open requests, and model-ranked open-case review. The assistant calculates answers locally and displays supporting aggregate evidence when available.

Predictions are optional if the trained model file is absent. The sample-backed browsing and data-quality pages may still work. Model workflows display setup guidance when training has not been completed.

The shared interface uses restrained gradients, hover/focus feedback, and short page transitions. Reduced-motion preferences are honored. The 3D visualization and its animation use only the local sample and remain descriptive, not live operational intelligence. AppTest covers page routing and behavior; real-browser responsiveness, accessibility, and browser-specific 3D rendering still require manual QA.

### Bonus product capabilities

Beyond the core supervised-classification requirement, the local prototype includes a deterministic analytics assistant with evidence, single-case and batch prediction, SHAP case/global explanations, aggregate PDF/CSV reporting, an interactive NYC map, and the optional animated 3D closure-time terrain. These are local research and demonstration capabilities; they do not represent production deployment, autonomous decision-making, a general-purpose LLM, or official city SLA enforcement.

### Short demonstration runbook

1. Start on **Executive dashboard** and explain the sample size, resolved/open split, research-only benchmark, and support-qualified category signals.
2. Open **Risk prioritization queue** and score open cases. Describe the ranking as uncalibrated and all cases as outcome-unknown; do not imply an official SLA breach.
3. Use **Case investigation** to show one case's intake attributes and local model explanation; explain that SHAP is not causal.
4. Open **Reports center**, choose a shorter creation-date window and borough/category, then download the aggregate PDF or CSV.
5. In **Grounded analytics assistant**, ask “Which borough has the highest 30-day benchmark rate?” and inspect the counts behind the comparison.
6. Finish on **Model evaluation** and **Data quality** with the temporal holdout results, errors, sample limits, and responsible-use caveats.

## 3. AI and machine-learning components

### Predictive model

The supervised target is defined only for valid resolved requests. Positive means elapsed creation-to-closure time is **greater than** 30 calendar days; closure within 30 days is negative. Open requests are right-censored and excluded from supervised labels.

Model features are constrained to information expected at request creation: creation-hour, weekday, month, weekend flag, agency, complaint type, borough, location type, and intake channel. Request IDs, coordinates, status, due date, closure fields, resolution text, and other post-intake information are not model inputs. Preprocessing is part of the serialized scikit-learn pipeline; unknown categories are handled.

Candidate models were compared using chronological data partitions and validation evidence. Identical creation timestamps are kept together across partitions and time-series folds. The held-out test is reserved for final evaluation. The operating threshold was selected on validation data. No probability calibration is deployed. The observatory reports Brier score, expected calibration error, and reliability bins for transparency, not calibrated probability claims.

### Explainable AI

SHAP attributions describe how inputs influence the fitted model's score relative to a background sample. They do **not** show causation, establish agency performance, or imply that changing a feature will change a real case outcome. Explanations support human investigation only.

### Local analytics assistant

The assistant uses lightweight natural-language intent and entity matching, then performs explicit pandas calculations over the local sample. It has no hosted LLM, external prompt service, RAG index, autonomous tool use, or external data access. For unsupported questions it states its supported topics instead of fabricating an answer. Open-case rankings use the saved classifier and are clearly labeled uncalibrated.

Example questions include “Which borough has the highest 30-day benchmark rate?”, “What is the median resolution time in Queens?”, “Which complaint category has the most requests?”, “How many requests are still open in each borough?”, and “Show the highest-risk open requests.” It can scope supported calculations to borough or complaint names present in the sample. The chat history exists only in the current Streamlit session.

## 4. Academic requirement coverage

| Requirement area | Evidence in this project | Boundary |
|---|---|---|
| Real problem and selected Idea 03 | NYC 311 resolution-risk decision-support prototype | No operational city deployment |
| Official data and provenance | Bounded source API, metadata inspection, retrieval manifest | Sample is capped and not random |
| Cleaning, quality, right-censoring | Quality summary and exclusion of unresolved outcomes | Historical resolved records may differ from open cases |
| EDA and measured findings | Reproducible sample analysis and figures | Findings are descriptive, not causal |
| Feature design and leakage prevention | Intake-time feature contract, preprocessing pipeline, regression tests | Some potentially useful post-intake fields are intentionally excluded |
| Model comparison and temporal evaluation | Baseline and multiple classifiers; timestamp-grouped chronological partitions and time-aware CV | External replication and calibration are not established |
| Metrics and error analysis | AP, ROC AUC, precision, recall, F1, confusion matrix, FP/FN | Results reflect only the recorded sample/test period |
| Saved pipeline and explainability | Serialized scikit-learn pipeline, reload test, global/local SHAP | Attributions are not causes; scores are uncalibrated |
| Working application and reporting | Twelve Streamlit workflows; case, batch, map, assistant, filtered PDF/CSV | Local prototype only; human review required |
| Testing and documentation | 20 tests, Ruff, 12-route AppTest, interaction checks, this consolidated guide | No full browser/accessibility/load/security audit |
| Hosted generative AI, RAG, deployment, monitoring | Explicitly documented as not implemented | No authorized provider, retrieval index, hosted service, or production monitor |

## 5. Data source, acquisition, and downloaded resources

### Official data

- **Dataset:** [NYC 311 Service Requests from 2020 to Present](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9)
- **Dataset ID:** `erm2-nwe9`
- **Socrata JSON endpoint:** <https://data.cityofnewyork.us/resource/erm2-nwe9.json>
- **Dataset metadata API:** <https://data.cityofnewyork.us/api/views/erm2-nwe9.json>
- **NYC Open Data terms:** <https://opendata.cityofnewyork.us/overview/nyc-open-data-terms-of-use/>

The ingestion program requests 17 selected columns through bounded date windows. Its defaults take up to 2,500 rows per quarter across 2020–2024 plus up to 3,000 recent open requests. It does not download the full multi-million-row dataset. The recorded 53,000-row sample uses latest-creation timestamp windows by quarter and a separately capped recent-open slice. The resulting sample is deterministic and **not random**. Retrieval settings and counts are recorded in a local manifest.

Raw sample files are intentionally ignored by Git and omitted from the delivery ZIP. A new user downloads the sample from the official API by running the ingestion command below. For a smaller development pull, use `python -m civicsense.ingest --rows-per-quarter 500 --open-rows 500`. To replace an existing generated sample, use `python -m civicsense.ingest --force` only when you intend to overwrite it. The package also contains the project source, focused tests, figures/evidence, configuration, and the saved model artifact where available. Training the model requires acquiring the data locally first.

The dataset describes `due_date` as an expected agency update date based on internal SLA rules; the metadata does not establish it as a resolution deadline. This project excludes it from both the target definition and model features. Review the current source terms before redistributing source-derived material; no explicit license ID was present in the inspected metadata.

## 6. Programs, libraries, and platforms

### Required to run locally

- **Python 3.11 or 3.12** — runtime. Download from <https://www.python.org/downloads/>.
- **Git** — clone and update the source repository. <https://git-scm.com/downloads>
- **A terminal** — Windows PowerShell is used in the commands below; macOS/Linux shells work with the equivalents provided.
- **A web browser** — opens the locally served Streamlit app at `http://localhost:8501`.
- **Internet access for initial acquisition and dependency installation** — the application itself runs locally after setup.

### Main Python packages

The pinned-compatible dependency ranges live in `requirements.txt`: pandas and NumPy for data processing; scikit-learn for preprocessing, classification, and metrics; SHAP for model attribution; Streamlit and Plotly for the user interface and charts; ReportLab for PDF exports; Requests for the public API; joblib for model loading; Matplotlib for reproducible figures; pytest and Ruff for quality checks.

### Project and data platforms

- **Source repository:** [CivicSense AI on GitHub](https://github.com/AbdelrahmanMuhammed2006/CivicSense-AI-Intelligent-311-Service-Request-SLA-Breach-Prediction-Urban-Operations-Platform)
- **Data provider:** NYC Open Data / Socrata, linked above.
- **User interface:** Streamlit running on the local computer.

No Microsoft 365 connection, paid AI API, API secret, hosted database, cloud deployment, or third-party training dataset is required. VS Code or another code editor is optional, not a runtime dependency.

## 7. Installation and first run (Windows PowerShell)

Open PowerShell and run:

```powershell
git clone https://github.com/AbdelrahmanMuhammed2006/CivicSense-AI-Intelligent-311-Service-Request-SLA-Breach-Prediction-Urban-Operations-Platform.git
Set-Location CivicSense-AI-Intelligent-311-Service-Request-SLA-Breach-Prediction-Urban-Operations-Platform
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
python -m civicsense.ingest
python -m civicsense.train
streamlit run app.py
```

If you installed Python 3.11 instead of 3.12, substitute `py -3.11` in the virtual-environment creation command. Streamlit prints a local URL (normally `http://localhost:8501`) and usually opens it in your browser. Keep the terminal running while you use the app. Stop the local server with **Ctrl+C**.

If PowerShell blocks virtual-environment activation, either use the current user execution-policy guidance from Microsoft, or call the environment executable directly as `.\.venv\Scripts\python.exe -m civicsense.ingest` and `.\.venv\Scripts\python.exe -m civicsense.train`; do not change machine-wide security settings just for this project.

## 8. macOS and Linux first run

Install Python 3.11 or 3.12, Git, and a C-compatible scientific Python environment as required by package wheels, then:

```bash
git clone https://github.com/AbdelrahmanMuhammed2006/CivicSense-AI-Intelligent-311-Service-Request-SLA-Breach-Prediction-Urban-Operations-Platform.git
cd CivicSense-AI-Intelligent-311-Service-Request-SLA-Breach-Prediction-Urban-Operations-Platform
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
python -m civicsense.ingest
python -m civicsense.train
streamlit run app.py
```

## 9. Common workflows

Run from the repository root with the project virtual environment active:

```text
Start the app:             streamlit run app.py
Acquire the bounded data:  python -m civicsense.ingest
Train and evaluate:        python -m civicsense.train
Recompute EDA:             python scripts/run_eda.py
Recompute SHAP evidence:   python scripts/run_shap_report.py
Run focused tests:         pytest
Check style:               ruff check .
Build and verify release:  python scripts/build_delivery.py
```

Data acquisition requires external access to NYC Open Data. EDA, training, reports, and the app operate on local files once downloaded. Do not delete the raw sample or the fitted model if you want to use the current app without repeating acquisition/training.

### Optional CSV batch scoring

Use the Batch Prediction Center's on-screen schema guidance and file-size/row limits (20 MiB and 100,000 rows). Inputs should provide a creation timestamp and may provide agency, complaint type, borough, location type, and submission channel. Missing supported categories are handled as unknown. Do not include post-resolution facts expecting them to be used as prediction inputs. Review the generated output locally before sharing it.

## 10. Project structure

| Path | Purpose |
|---|---|
| `app.py` | Streamlit UI: dashboard, case workflows, evaluation, reports, map, and assistant |
| `src/civicsense/ingest.py` | Bounded official Socrata API acquisition and retrieval manifest |
| `src/civicsense/data.py` | Cleaning, target construction, safe intake-time features, and data-quality measures |
| `src/civicsense/train.py` | Chronological split, model comparison/tuning, evaluation, and pipeline serialization |
| `src/civicsense/predict.py` | Model loading and prediction contract |
| `src/civicsense/explainability.py` | SHAP evidence and local reason summaries |
| `src/civicsense/assistant.py` | Transparent natural-language question routing and grounded local calculations |
| `src/civicsense/reporting.py` | Filtered summaries and aggregate-only PDF/CSV reports |
| `src/civicsense/batch.py` | CSV schema/size validation and batch prediction export |
| `tests/` | Regression tests for data, model, batch, reporting, explanations, and assistant behavior |
| `scripts/run_eda.py` | Reproducible sample quality and exploratory-analysis evidence |
| `scripts/run_shap_report.py` | Reproducible global/local SHAP evidence |
| `scripts/build_delivery.py` | Tests, lint, AppTest interactions, consolidated guide PDF, and ZIP validation |
| `data/raw/` | Locally acquired source sample and manifest; ignored by Git and excluded from ZIP |
| `models/` | Serialized model and training metadata |
| `reports/generated/` | Machine-readable metrics, checks, and generated evidence |
| `docs/` | This complete guide in Markdown and PDF |
| `private_submission/` | Local-only academic material; ignored by Git |

### Data and model flow

1. `python -m civicsense.ingest` queries bounded windows from the official NYC API and stores the source sample and manifest locally.
2. Cleaning checks IDs, timestamps, categories, and outcomes; open/invalid rows are not incorrectly labeled as negatives.
3. Feature construction creates only intake-time features, then a scikit-learn pipeline fits preprocessing and classifier steps on training data.
4. Chronological training/validation/test partitions and time-series folds keep tied timestamps together; validation is used for model selection and threshold choice.
5. The saved pipeline serves interactive and batch scoring; SHAP explains model behavior using fitted preprocessing.
6. The Streamlit UI and assistant calculate local summaries; the Reports Center exports aggregates, and tests validate supported behavior.

## 11. Model methodology and interpretation

The pipeline compares a majority baseline and several distinct classifiers, then selects/tunes using chronological validation and time-aware cross-validation. All records sharing an exact creation timestamp stay in the same split/fold. Test results are reported only on the later held-out interval.

The recorded run achieved average precision 0.601, ROC AUC 0.959, precision 0.528, recall 0.554, and F1 0.541 on 7,443 test records at the validation-selected threshold. The project saves the threshold and model metadata. Scores should be treated as uncalibrated ranking signals, not individual probabilities. The observatory also reports Brier score, expected calibration error, and score-bin reliability evidence without enabling calibration. Performance can shift as service mix, policy, reporting, or data quality changes.

False positives create unnecessary review; false negatives leave some benchmark-positive cases unflagged. No output automatically changes service priority, entitlement, or agency performance. Compare subgroup performance and inspect data quality before any operational use.

## 12. Privacy, security, and responsible use

- Keep raw data, `.env`, private team information, and private submission material out of public Git.
- The final ZIP excludes the raw/interim/processed source-data directories, Git metadata, virtual environments, caches, `.env`, and the ZIP itself. The explicitly private academic report/team information is included only in the local delivery archive for its intended submission context.
- Do not add credentials to source files or share private submission materials publicly.
- Aggregate Reports Center exports omit request IDs, addresses, and coordinates. Other local case tools may display sampled request references for human investigation.
- The assistant does not invoke an external model or send question text or records to a third party.
- Predictions and SHAP are not causal explanations. Human review, appropriate access controls, privacy review, and deployment governance would be required before operational use.

## 13. Verification and release contents

The 18-test suite covers date parsing, target construction and censoring, feature leakage, timestamp-safe splits, pipeline reload/inference, batch validation/exports, model explanations, aggregate reporting, and assistant scoping/fallbacks.

The delivery builder runs the test suite, Ruff, starts the app through Streamlit AppTest, navigates every configured page, checks that the Reports Center date filter changes the matching count, and verifies both download controls. It generates/validates the unified guide PDF, private academic report, and local delivery ZIP. The release validation also checks PDF integrity and required private/public separation.

The final ZIP is `CivicSense_AI_Final_Delivery.zip` in the project root. It is intentionally ignored by Git. It is a local handoff package, not a public release artifact. Review the contents before sending it to anyone.

The automated app test is not a full browser, accessibility, load, or security audit. It confirms the coded workflow and report-control presence, not a real user's browser download experience.

## 14. Troubleshooting

| Symptom | Action |
|---|---|
| The app says the local sample is missing | Activate the project environment and run `python -m civicsense.ingest`; check internet access and the API response. |
| The app says no saved model is loaded | Run `python -m civicsense.train` after successful acquisition. |
| `No module named civicsense` | Activate `.venv`, run `pip install -e .`, and retry from the repository root. |
| Dependency installation fails | Confirm Python 3.11/3.12 and upgrade pip; inspect the full package error rather than installing random packages. |
| Streamlit port 8501 is already in use | Stop the other local Streamlit process or start this app with `streamlit run app.py --server.port 8502`. |
| A report has no benchmark rate | The selected filters may contain no valid resolved outcomes; open outcomes remain unknown. |
| The assistant cannot answer a question | Rephrase using a supported example shown in the assistant page. Unsupported requests receive a capability explanation rather than a guessed answer. |
| Model output appears as a probability | Treat it as an uncalibrated score. Do not interpret it as a calibrated individual likelihood. |

## 15. Project boundaries and future work

The verified project is a local research prototype. It does not include hosted deployment, accounts/authentication, a production database, paid LLM integration, retrieval-augmented generation, autonomous agents, a citywide random sample, official category-specific service deadlines, calibrated probabilities, live data refresh, monitoring, or operational integration. These should only be added with explicit data, privacy, security, accessibility, governance, and hosting decisions.

The highest-value future research is to confirm authoritative service-resolution goals, improve representative temporal sampling, evaluate calibration and subgroup error, test browser accessibility, and assess robustness to recent policy/data shifts. A hosted generative assistant is not needed to use the current local assistant and should not be added without an approved provider and privacy design.

## 16. Reference links

- [Project GitHub repository](https://github.com/AbdelrahmanMuhammed2006/CivicSense-AI-Intelligent-311-Service-Request-SLA-Breach-Prediction-Urban-Operations-Platform)
- [NYC 311 dataset landing page](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9)
- [NYC 311 Socrata API](https://data.cityofnewyork.us/resource/erm2-nwe9.json)
- [NYC 311 dataset metadata](https://data.cityofnewyork.us/api/views/erm2-nwe9.json)
- [NYC Open Data Terms of Use](https://opendata.cityofnewyork.us/overview/nyc-open-data-terms-of-use/)
- **Machine Learning Project Requirements** — user-supplied academic attachment; no public URL.
- **Project Ideas, Idea 03** — user-supplied academic attachment; no public URL.
- [Python downloads](https://www.python.org/downloads/)
- [Streamlit documentation](https://docs.streamlit.io/)
- [pandas documentation](https://pandas.pydata.org/docs/)
- [scikit-learn documentation](https://scikit-learn.org/stable/)
- [SHAP documentation](https://shap.readthedocs.io/)
- [Plotly Python documentation](https://plotly.com/python/)
- [Git documentation](https://git-scm.com/doc)

No separate SRS, additional rubric, official category-specific service goal, or resolution-SLA source was supplied. The requirements attachment and Idea 03 were treated as the primary academic sources; their original files are user-supplied materials, not redistributed in the repository.

---

This guide consolidates the project's purpose, evidence, methodology, architecture, setup, operation, sources, responsible-use limits, and release procedure. The linked project files remain the executable implementation; this guide is the single maintained user-facing project manual.
