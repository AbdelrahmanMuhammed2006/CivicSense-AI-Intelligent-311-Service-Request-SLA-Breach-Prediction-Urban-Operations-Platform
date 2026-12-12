# Model Card — CivicSense AI NYC 311 Research Pipeline

## Model identity

- **Task:** Binary classification for research-benchmark resolution-risk ranking.
- **Dataset:** NYC Open Data 311 Service Requests (`erm2-nwe9`), locally acquired deterministic sample.
- **Saved artifact:** `models/civicsense_pipeline.joblib`.
- **Estimator:** `HistGradientBoostingClassifier` inside a complete preprocessing/model pipeline.
- **Feature contract:** Four creation-time numeric fields plus five intake categories; see `DATA_DICTIONARY.md`.
- **Target:** Valid resolved closure strictly later than creation plus 30 calendar days.

## Intended use

Academic demonstration and human-reviewed triage research on a bounded local sample. The app can rank open cases, display support warnings, and show local SHAP attribution. It does not update municipal systems or dispatch crews.

## Prohibited or unsupported uses

- Do not use the score as an official SLA determination, calibrated breach probability, or guarantee.
- Do not make eligibility, enforcement, employee-performance, or automated case-handling decisions from it.
- Do not infer that changing a modeled feature or dispatch policy will cause a different result.
- Do not extrapolate performance to all NYC requests, another city, or a future cohort without validation.

## Data and validation

The sample has 53,000 records, including 49,623 resolved outcomes and 3,377 right-censored open requests. Its deterministic sampling is not citywide-representative. Splits are chronological and identical creation timestamps remain together. Candidate selection and threshold choice use validation data; the latest test period is held out.

| Chronological test metric | Value |
|---|---:|
| Rows | 7,443 |
| Average precision | 0.6009 |
| ROC-AUC | 0.9592 |
| F1 | 0.5408 |
| Validation-selected threshold | 0.2983 |
| Brier diagnostic | 0.02965 |
| ECE diagnostic | 0.0060 |

The confusion matrix at the validation-selected threshold is TN=6,879, FP=187, FN=168, TP=209. These are sample-specific estimates; external validation is not available.

## Calibration and uncertainty

The deployed artifact is **not calibrated**. `predict_proba` values are treated as raw ranking scores. Brier score, ECE, and reliability bins are diagnostics only. The telemetry helper returns no breach probability, calibrated entropy, or confidence band for the shipped model. It does not describe raw-score entropy as epistemic uncertainty.

## Explainability and robustness

Permutation-SHAP local and global summaries are available for model inspection. Contributions indicate how the fitted model's output changes relative to a background sample, not causal effects. OOD flags report unseen/rare category and joint support based on training-only counts. PSI uses fixed training-period bins; categorical TVD is reported as a separate descriptive distance. Neither drift nor OOD flags prove failure.

No intervention variables or treatment assignment support action counterfactuals. The counterfactual helper explicitly reports that limitation rather than generating fictional savings or risk reductions.

## Known limitations and monitoring

- The 30-day benchmark is not an official NYC resolution SLA.
- Open cases have unknown eventual outcomes and are not used as negatives.
- The sample is capped and deterministic; representativeness is unestablished.
- No causal design, intervention log, or external validation set is available.
- Borough/agency slice metrics are descriptive and not fairness certification.
- Drift comparisons are offline sample/batch monitors, not live production telemetry.
- No production deployment, service-level objective, or automatic retraining is configured.

Revalidate the data contract, temporal split, calibration, subgroup support, and intervention evidence before any operational deployment.
