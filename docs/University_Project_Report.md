# CivicSense AI
## University Academic Project Report

- **Project title:** CivicSense AI: Proactive SLA-Breach Risk Intelligence for NYC 311 Service Requests
- **Academic idea:** Idea 03 — 311 Service Request SLA-Breach Risk
- **Domain:** Smart Cities & Mobility
- **Machine-learning task:** Supervised binary classification
- **Dataset:** NYC Open Data, 311 Service Requests from 2020 to Present (`erm2-nwe9`)

**Institution, faculty/department, course, instructor/TA, group/section, and individual roster:** Not reproduced in this public copy. Student names and IDs are withheld as sensitive educational identifiers; missing academic cover details are not invented. Public attribution: **CivicSense AI project team**.

## Abstract

CivicSense AI is a local research prototype that uses information available when an NYC 311 request is created to rank historical analogues against a transparent 30-calendar-day closure benchmark. The system combines a creation-time leakage firewall, right-censor-aware labels, chronological model evaluation, local and global SHAP explanations, a supervisor triage queue, and descriptive monitoring. Its saved scikit-learn pipeline contains a fitted `ColumnTransformer` and `HistGradientBoostingClassifier`. On the held-out chronological test set, average precision was 0.6009, ROC-AUC was 0.9592, F1 was 0.5408, and macro F1 computed from the reported confusion matrix was 0.7578. The score is **not calibrated**. The 30-day benchmark is **not an official NYC SLA**, the bounded sample is not citywide-representative, and all outputs are human-reviewed research evidence—not dispatch decisions.

## 1. Project idea and real-world municipal problem

NYC 311 receives service requests across many agencies, complaint types, locations, and operating conditions. Work may require inspection, specialist equipment, inter-agency coordination, or follow-up. A supervisor reviewing a large queue may need a consistent way to identify cases that merit earlier attention without confusing a model score with a guaranteed outcome.

This project studies Idea 03: **311 Service Request SLA-Breach Risk**. For a valid resolved request, the research label is positive when its closure occurs strictly more than 30 calendar days after creation. The model uses only creation-time attributes to produce a ranking signal. The application adds a priority queue, scenario simulator, local explanations, aggregate analytics, and operator-facing caveats. It does not connect to NYC systems, change service requests, or dispatch crews.

### Research target and cohort

The 30-day value is a transparent project benchmark, **not an official citywide or category-specific service deadline**. Dataset `due_date` is not used as a closure deadline. Open requests are right-censored: their final resolution time is unknown, so they are excluded from supervised labels rather than marked as successful.

## 2. Practical benefits and civic value

| Audience | Bounded research benefit | Safeguard |
|---|---|---|
| Supervisors | Sort sampled open cases for review using a consistent model score and configurable review threshold. | The score is uncalibrated; a human verifies the case and applicable policy. |
| Field operations | Explore workload patterns by borough, complaint category, and intake time. | Aggregate patterns do not establish causes, agency performance, or action effects. |
| Analysts | Inspect creation-time features, validation evidence, SHAP associations, and distribution shifts. | The sample is capped and representativeness is unestablished. |
| Residents | Support research into earlier, more transparent attention to service requests. | No resident-level benefit or real-world impact has been measured. |

No prevented-delay count, realized savings, causal intervention effect, or citywide impact is claimed.

## 3. Dataset provenance and creation-time leakage firewall

**Publisher:** NYC Open Data. **Dataset:** *311 Service Requests from 2020 to Present*, identifier `erm2-nwe9`. **Dataset page:** [data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9). **API metadata:** [Socrata dataset documentation](https://dev.socrata.com/foundry/data.cityofnewyork.us/erm2-nwe9). **Bundled acquisition:** `data/raw/nyc_311_sample.csv` plus its metadata manifest.

The deterministic local acquisition contains **53,000 rows**: **49,623 resolved** records eligible for valid supervised outcomes and **3,377 open/right-censored** records whose final outcomes are unknown. This bounded sample is not random and must not be presented as a representative census of NYC requests.

### Target and allowed intake features

The frozen nine-feature model contract is:

| Feature | Type | Availability |
|---|---|---|
| `created_hour` | Numeric, 0–23 | Derived from creation timestamp |
| `created_weekday` | Numeric, Monday=0 through Sunday=6 | Derived from creation timestamp |
| `created_month` | Numeric, 1–12 | Derived from creation timestamp |
| `created_is_weekend` | Numeric binary | Derived from creation timestamp |
| `agency` | Categorical | Recorded at intake |
| `complaint_type` | Categorical | Recorded at intake |
| `borough` | Categorical | Recorded at intake |
| `location_type` | Categorical | Recorded at intake |
| `open_data_channel_type` | Categorical | Recorded at intake |

`created_date` is a transformation input; the pipeline uses only its derived time features. `Closed Date`, `Status`, resolution descriptions, update timestamps, elapsed duration, `due_date`, identifiers, precise coordinates, ZIP codes, and other post-creation or non-approved fields are excluded from the model feature set. The shared schema is enforced in `src/civicsense/config.py`, `data.py`, and `predict.py`.

## 4. Frameworks, libraries, and software stack

| Area | Technologies | Role |
|---|---|---|
| Language/runtime | Python 3.11–3.12 | Application, data pipeline, modeling, tests |
| Data handling | Pandas, NumPy | Validation, feature derivation, aggregation |
| Machine learning | scikit-learn, joblib | Chronological modeling, fitted preprocessing pipeline, model persistence |
| Explainable AI | SHAP | Local/global model attribution |
| Interactive application | Streamlit, Plotly, PyDeck | Five-tab interface, charts, maps |
| Notebook | Jupyter, JupyterLab, ipykernel, nbformat, nbconvert | Reproducible, executed ML walkthrough |
| Reports and packaging | Mistune, ReportLab, Python standard library | Markdown rendering, PDF generation, verified ZIP packaging |
| Quality assurance | pytest, Ruff, Streamlit AppTest | Unit tests, lint, UI interaction smoke checks |
| Source control | Git and GitHub | Version history and project delivery |

Dependency ranges are maintained in `requirements.txt`; individual environment package versions are not treated as evidence of model quality.

## 5. Machine-learning methodology and evaluation results

### Workflow

1. Validate source rows and timestamps; preserve unresolved cases as outcome-unknown.
2. Derive the target only for valid resolved records.
3. Keep identical creation timestamps together in chronological train/validation/test partitions.
4. Fit preprocessing and the estimator within the training pipeline; select candidates and the decision threshold using validation data.
5. Hold out the later chronological test period for final reporting.
6. Preserve the existing serialized feature schema and fitted pipeline for inference.

The saved estimator is `HistGradientBoostingClassifier` inside a scikit-learn `Pipeline(ColumnTransformer, classifier)`. The model is not retrained merely to add application or report features.

### Validation candidate comparison

The following values come from the stored candidate-comparison results. They are candidate-selection evidence, not final held-out test results. Candidate comparison artifacts store F1 rather than candidate macro F1.

| Validation candidate | F1 | Average precision (PR-AUC) | ROC-AUC | Brier diagnostic |
|---|---:|---:|---:|---:|
| Majority baseline | 0.0000 | 0.0421 | 0.5000 | 0.0421 |
| Logistic regression | 0.3883 | 0.5400 | 0.9639 | 0.0872 |
| Extra Trees | 0.4767 | 0.6393 | 0.9667 | 0.0536 |
| HistGradientBoosting | 0.5625 | 0.6720 | 0.9716 | 0.0240 |

### Chronological held-out test evidence

| Metric | Value |
|---|---:|
| Held-out records | 7,443 |
| Accuracy | 0.9523 |
| Precision | 0.5278 |
| Recall | 0.5544 |
| F1 | 0.5408 |
| Macro F1, calculated from the confusion matrix | 0.7578 |
| ROC-AUC | 0.9592 |
| Average precision (PR-AUC) | 0.6009 |
| Brier score diagnostic | 0.02965 |
| Expected calibration error diagnostic | 0.00600 |
| Validation-selected threshold | 0.2983 |
| Confusion matrix (TN, FP, FN, TP) | 6,879; 187; 168; 209 |

The threshold was selected on the validation period, not on the held-out test. The saved model is **not calibrated**: Brier score, ECE, and reliability plots are diagnostics and do not establish probability calibration. Threshold sliders are operational scenarios, not automatic decisions.

## 6. Explainable AI, borough audit, and visual evidence

Permutation-SHAP attributions identify how the fitted model associates input features with its score relative to a background sample. They do not prove that a feature causes a delay. The dataset contains no treatment or intervention outcomes; the counterfactual interface therefore reports that operational action effects cannot be estimated.

The borough and agency audit reports support, recall, precision, macro F1, false-alarm rate, observed benchmark rate, and predicted-review rate on the same chronological test cohort. These descriptive slices are not a fairness certification; case mix and operational capacity may differ.

### Evaluation figures

![Global SHAP feature importance](../reports/generated/pdf_figures/shap_global_importance.png)

![Held-out model comparison](../reports/generated/pdf_figures/validation_model_comparison.png)

![Borough research-benchmark rate](../reports/generated/pdf_figures/benchmark_rate_by_borough.png)

![Complaint research-benchmark rate](../reports/generated/pdf_figures/benchmark_rate_by_complaint.png)

### Five-tab application screenshots

![Home and project overview](../reports/ui_screenshots/01_home_overview.png)

![Priority triage queue](../reports/ui_screenshots/02_triage_queue.png)

![Ticket risk simulator](../reports/ui_screenshots/03_ticket_simulator.png)

![Visual analytics and SHAP](../reports/ui_screenshots/04_analytics_shap.png)

![Complete guide and viva](../reports/ui_screenshots/05_guide_viva.png)

## 7. System overview and team contribution areas

```text
NYC Open Data 311 sample
  -> validation, censoring-aware label, creation-time feature firewall
  -> chronological train / validation / test evaluation
  -> saved preprocessing + HistGradientBoosting pipeline
  -> five-tab Streamlit interface: queue, simulator, analytics, guide
  -> local SHAP, OOD/drift diagnostics, aggregate analysis, human review
```

| Contribution area | Project artifact |
|---|---|
| Data engineering | Bounded Socrata acquisition, schema validation, quality diagnostics, right-censor handling |
| Machine learning | Creation-time pipeline, chronological evaluation, threshold selection, saved inference artifact |
| Explainability and governance | SHAP, OOD support, PSI/TVD monitoring, calibration and fairness cautions |
| Product and interface | Five-tab Streamlit workflows, responsive styling, queue, simulator, analytics, and mobile companion |
| Quality and documentation | Automated tests, executed notebook, reproducible reports, file map, and viva materials |

The public report does not associate these workstreams with individual student identities.

## Limitations and responsible use

- The 30-day project benchmark is not an official NYC SLA or category-specific deadline.
- The acquisition is bounded and deterministic; representativeness and future-cohort performance are unestablished.
- Open requests are right-censored and excluded from supervised labels.
- The score is uncalibrated; threshold sensitivity is not a probability guarantee.
- SHAP attribution, borough metrics, and drift diagnostics are descriptive, not causal findings or fairness guarantees.
- There is no validated intervention effect, live municipal integration, automatic dispatch, or measured resident benefit.
- Operational use would require authoritative targets, representative temporal validation, calibration studies, privacy/security review, accessibility testing, and accountable human governance.

## References

1. NYC Open Data, [311 Service Requests from 2020 to Present, dataset `erm2-nwe9`](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9).
2. Socrata, [API metadata and documentation](https://dev.socrata.com/foundry/data.cityofnewyork.us/erm2-nwe9).
3. scikit-learn, [User Guide](https://scikit-learn.org/stable/user_guide.html).
4. SHAP, [Documentation](https://shap.readthedocs.io/).
5. Streamlit, [Documentation](https://docs.streamlit.io/).
6. Plotly, [Python documentation](https://plotly.com/python/).
