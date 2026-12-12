# Data Dictionary and Leakage Firewall

## Target

| Field | Definition | Use |
|---|---|---|
| `sla_breach` | `1` when a valid resolved request closes strictly more than 30 calendar days after creation; otherwise `0` | Supervised label only; not an official SLA |
| Open request | No valid closure timestamp yet | Outcome-unknown/right-censored; excluded from supervised training labels |

## Model input schema

The fitted pipeline expects exactly these nine creation-time features:

| Feature | Type | Source/derivation | Domain or interpretation |
|---|---|---|---|
| `created_hour` | Numeric integer | Hour of `created_date` | 0–23 |
| `created_weekday` | Numeric integer | Day of week from `created_date` | 0–6, Monday=0 |
| `created_month` | Numeric integer | Month from `created_date` | 1–12 |
| `created_is_weekend` | Numeric binary | Whether creation weekday is Saturday/Sunday | 0/1 |
| `agency` | Categorical | Agency at intake | Fitted levels retained in the pipeline |
| `complaint_type` | Categorical | Complaint category at intake | Fitted levels retained in the pipeline |
| `borough` | Categorical | Borough at intake | Fitted levels retained in the pipeline |
| `location_type` | Categorical | Coarse location type at intake | Fitted levels retained in the pipeline |
| `open_data_channel_type` | Categorical | Intake channel | Fitted levels retained in the pipeline |

The saved encoder has 17 agency, 175 complaint-type, 7 borough, 91 location-type, and 4 channel levels. Exact vocabulary and infrequent-category grouping are artifact-specific and are exposed by the app's Data Dictionary workspace; do not replace them with a hand-maintained vocabulary.

## Prediction-time contract

`created_date` is required. The shared `make_features` function derives the four numeric time features and supplies missing categorical values as `Unknown`. Prediction inputs must retain the saved nine-column order. `src/civicsense/batch.py` validates bounded CSV uploads before the pipeline is called.

## Leakage firewall

| Source fields or field families | Policy | Reason |
|---|---|---|
| `unique_key` and other identifiers | Excluded | Not predictive intake context; avoid memorization and unnecessary exposure |
| `closed_date`, `duration_days`, `sla_breach` | Excluded from inputs | Contain or directly encode the outcome |
| `due_date` | Excluded | Source semantics are expected update date, not resolution deadline; not available as a verified SLA |
| `status`, `resolution_description`, update timestamps | Excluded | Post-creation workflow/outcome information |
| `latitude`, `longitude`, incident ZIP, exact address | Excluded | Not part of approved model schema; reduce location sensitivity and leakage risk |
| `agency_name`, `descriptor`, resolution text | Excluded | Outside the frozen feature contract; some values may be post-intake or high-cardinality detail |
| `created_date` | Transformation input only | Raw timestamp is converted to the four approved time fields |

The exclusion check and ordered feature contract are implemented in `src/civicsense/config.py`, `src/civicsense/data.py`, and `src/civicsense/predict.py`. The model pipeline is not retrained merely to add UI or monitoring features.

## Quality and censoring

The local acquisition contains 53,000 rows; 49,623 resolved records are eligible for supervised outcomes, and 3,377 currently open records remain unknown. Records with invalid creation/closure relationships are excluded from supervised outcomes by the cleaning contract. Long valid resolution durations are inspected and retained; they are not blindly deleted or capped.

## Interpretation cautions

- `risk_score` is an uncalibrated model score for ranking.
- A score threshold is a decision setting, not a probability.
- Shannon entropy is only labeled as binary predictive uncertainty when a validated calibrated probability is explicitly provided; it is not, by itself, epistemic/model uncertainty.
- SHAP describes fitted-model association, not causation.
- Intake-field substitutions are not validated operational interventions.
