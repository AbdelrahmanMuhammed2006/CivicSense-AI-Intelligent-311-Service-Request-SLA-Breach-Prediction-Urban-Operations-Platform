# CivicSense AI — University Project Final Report

**Full title:** CivicSense AI — Intelligent 311 Service Request SLA-Breach Prediction & Urban Operations Platform
**Project idea:** Idea 03 — 311 Service Request SLA-Breach Risk
**Category:** Advanced / Featured
**Domain:** Smart Cities & Mobility
**Task:** Supervised classification
**Report type:** Public-safe academic report

> **Academic metadata note:** The accessible repository sources did not provide a verified university/faculty, course or section identifier, instructor, supervisor, or teaching-assistant name. These details are therefore not asserted here. The exact student roster is maintained only in the local private submission copy and is deliberately absent from this public report and its generated HTML/PDF.

## Abstract

CivicSense AI is a local research prototype that investigates whether creation-time attributes from NYC 311 requests can help rank historically resolved requests by risk of exceeding a transparent 30-calendar-day closure benchmark. The project uses a bounded real-data sample from NYC Open Data, excludes unresolved cases from supervised labels because their outcomes are right-censored, and enforces a creation-time feature firewall. A timestamp-grouped chronological evaluation was used to reduce temporal leakage. A fitted preprocessing and HistGradientBoosting pipeline achieved held-out average precision of 0.6009, ROC-AUC of 0.9592, and F1 of 0.5408 at a threshold selected on validation data. The application adds SHAP-based model explanations, support warnings, batch triage, a deterministic offline assistant, descriptive drift monitoring, and aggregate reports. The score is not calibrated, the 30-day benchmark is not an official NYC SLA, and the selected sample is not citywide-representative. All outputs are decision-support research artifacts requiring human review.

## 1. Introduction and problem statement

Municipal request systems receive heterogeneous service requests that may require different agencies, work types, and coordination. Supervisors need a transparent way to inspect unresolved cases and compare them against historical patterns. This project tests whether information available at request creation can provide useful ranking signals without using post-creation outcomes.

The system is not connected to NYC operations. It does not dispatch staff or modify a request. The product objective is to demonstrate an auditable ML workflow and operationally understandable interface.

## 2. Objectives and scope

1. Use the specified official NYC 311 dataset rather than synthetic training data.
2. Define a reproducible resolution-time research target without claiming an unsupported official SLA.
3. Keep features within the request-creation information boundary.
4. Use chronological, timestamp-grouped train/validation/test evaluation.
5. Compare model performance with relevant classification metrics and report calibration diagnostics honestly.
6. Explain model outputs using local/global SHAP while distinguishing association from causation.
7. Provide a local Streamlit interface for queue prioritization, case inspection, evaluation, monitoring, and reporting.
8. Document limitations, source provenance, responsible use, and reproducibility.

## 3. Source data and target construction

The source is NYC Open Data's 311 Service Requests from 2020 to Present, dataset `erm2-nwe9`. The local acquisition is bounded to 53,000 records and is not a random sample. It contains 49,623 resolved rows eligible for supervised outcomes and 3,377 currently open rows whose final outcomes are unknown.

For eligible resolved cases, `sla_breach = 1` when closure occurs strictly more than 30 calendar days after creation; otherwise it is zero. Open records are treated as right-censored and excluded from training labels. The source `due_date` field is not used as a closure deadline; its documented meaning is an expected update date. The 30-day threshold is a research convention, not an official citywide SLA.

## 4. Data preparation and feature design

The feature pipeline derives four numeric values from `created_date`: hour, weekday, month, and weekend indicator. Five categorical intake fields are retained: agency, complaint type, borough, location type, and intake channel. The complete nine-field contract is frozen in the serialized preprocessing/model pipeline.

Identifiers, closure dates, status, resolution/update text, elapsed duration, expected update date, coordinates, ZIP codes, and exact addresses are excluded. This prevents post-outcome leakage and limits unnecessary location detail. Invalid date relationships are handled by the cleaning contract. Long valid durations are inspected rather than removed solely for being extreme.

## 5. Methodology

The project uses a scikit-learn `Pipeline` with a fitted `ColumnTransformer` and `HistGradientBoostingClassifier`. Baseline and candidate models are compared using training and validation periods. Identical creation timestamps remain together across partitions and time-aware CV folds. Candidate selection and threshold choice occur on validation data; the later chronological test set is held out for final measurement.

Average precision is reported to characterize positive-class retrieval under imbalance, while ROC-AUC describes ranking discrimination over thresholds. F1, precision, recall, confusion matrix, Brier score, expected calibration error, and reliability data provide complementary operational and probability-quality diagnostics. The model was **not calibrated**: Brier/ECE are diagnostics, and scores are not represented as calibrated probabilities.

## 6. Results

| Held-out chronological test result | Value |
|---|---:|
| Number of records | 7,443 |
| Average precision (PR-AUC) | 0.6009 |
| ROC-AUC | 0.9592 |
| F1 at validation-selected threshold | 0.5408 |
| Threshold selected on validation | 0.2983 |
| Brier diagnostic | 0.02965 |
| Expected calibration error diagnostic | 0.0060 |
| Confusion matrix (TN, FP, FN, TP) | 6,879; 187; 168; 209 |

The reported figures apply only to this sample, frozen target, split, and model artifact. They do not establish generalization to a future operational population.

## 7. Explainability and system implementation

Permutation-SHAP global and local explanations are produced from the saved model and aligned to the original input fields. They identify model associations, not causes or guaranteed outcomes. The ten-workspace Streamlit command center includes aggregate overview, complaint exploration, prioritized queue, batch scoring, case investigation, prediction studio, global explanations, geographic/temporal summaries, equity slices, threshold/evaluation diagnostics, drift/quality monitoring, aggregate reports, data dictionary, local assistant, and viva content.

The assistant is deterministic and offline. It extracts a bounded set of filters and computes answers from local data. The OOD monitor compares incoming categories/support combinations with training-only support counts. Drift uses numeric PSI and categorical TVD against a training-only reference. These diagnostics are descriptive; they are not automatic retraining commands. No intervention/treatment data exists, so the counterfactual feature reports that an operational action effect cannot be estimated.

## 8. Testing and reproducibility

The repository includes focused pytest coverage for target definition, leakage, data validation, chronological splitting, pipeline reload, unseen categories, SHAP alignment, batch behavior, assistant behavior, reporting, terrain aggregation, and v2 governance/drift helpers. Ruff and Streamlit AppTest provide static/style and route-interaction checks. The executed notebook reproduces the project workflow using the real local sample and saved pipeline. The environment/dependency contract is declared in `requirements.txt` and `pyproject.toml`.

The source dataset must be reacquired using `python -m civicsense.ingest` before training or running data-dependent screens. Data and private team materials are intentionally excluded from the public archive.

## 9. Ethics, limitations, and risk controls

- The sample is deterministic, capped, and not citywide-representative.
- Open requests are right-censored and excluded from supervised labels; current open cases may differ from historical resolved cases.
- The target does not encode official city SLA policy, category-specific deadlines, holidays, or business hours.
- The fitted score is uncalibrated. A threshold controls a research operating point and crew-load scenario, not an entitlement or definitive risk probability.
- Historical patterns and SHAP attribution do not establish causal mechanisms or agency quality.
- Borough/agency subgroup comparisons are descriptive and may reflect different case mix and capacity; they are not a fairness certification.
- OOD and drift warnings indicate distribution support/shift only, not failure or a requirement to retrain.
- No production deployment, authentication, official API integration, or automated dispatch is configured.

## 10. Conclusion and future work

CivicSense AI demonstrates a complete, explainable, reproducible ML prototype using real NYC 311 data under a creation-time information boundary. The primary contribution is an integrated governance-aware workflow: explicit censoring, chronological validation, artifact-backed inference, SHAP explanation, support/drift monitoring, and human-review UI. Future research should obtain authoritative category-specific resolution goals, evaluate on independently sampled future data, study calibration under a deployment-representative cohort, assess subgroup reliability with appropriate uncertainty, and collect ethically governed intervention evidence before estimating action effects.

## References

1. NYC Open Data, [311 Service Requests from 2020 to Present, dataset `erm2-nwe9`](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9).
2. Socrata, [API documentation for `erm2-nwe9`](https://dev.socrata.com/foundry/data.cityofnewyork.us/erm2-nwe9).
3. scikit-learn, [User Guide](https://scikit-learn.org/stable/user_guide.html).
4. SHAP, [Documentation](https://shap.readthedocs.io/).
5. Streamlit, [Documentation](https://docs.streamlit.io/).
6. Plotly, [Python documentation](https://plotly.com/python/).
