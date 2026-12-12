# CivicSense AI — Viva Defense Master Guide

This guide contains 45 concise, evidence-based questions. Refer to the saved model metadata, data dictionary, and executed notebook for the exact artifact and split. Do not describe the benchmark as an official SLA, the score as calibrated, or an explanation as causal.

## Project framing

### Q01 — What is CivicSense AI?
It is a local research prototype that ranks NYC 311 cases using creation-time information and supports human review with explanations, monitoring, and aggregate analysis.

### Q02 — What is the academic idea?
Idea 03, “311 Service Request SLA-Breach Risk,” in the Smart Cities & Mobility domain.

### Q03 — What problem does it address?
It tests whether intake attributes help identify historical cases likely to take longer than a transparent research benchmark, so an analyst can inspect priorities earlier.

### Q04 — Who is the intended user?
Academic reviewers and service-operations analysts. The prototype does not connect to city case-management or dispatch systems.

### Q05 — Why is this an advanced project rather than only a classifier?
It includes bounded real-data acquisition, a leakage firewall, right-censoring treatment, chronological evaluation, SHAP, batch workflows, threshold/equity/drift diagnostics, privacy-limited reports, and a multi-workspace UI.

## Data, target, and features

### Q06 — What is the source dataset?
NYC Open Data’s “311 Service Requests from 2020 to Present,” dataset ID `erm2-nwe9`, accessed through its public Socrata interface.

### Q07 — How large is the acquired sample?
The local bounded sample contains 53,000 records: 49,623 resolved cases eligible for outcome labels and 3,377 open cases with unknown outcomes.

### Q08 — Is the sample representative of all NYC requests?
That has not been established. It is deterministically capped using time windows and should not be treated as a random or citywide-representative sample.

### Q09 — How is the positive class defined?
A resolved request is positive when its closure occurs strictly more than 30 calendar days after creation.

### Q10 — Is 30 days an official NYC SLA?
No. It is a transparent project research benchmark, not an official citywide or category-specific resolution deadline.

### Q11 — Why not use `due_date`?
Dataset metadata describes it as an expected update date; that is not sufficient evidence that it is the final resolution deadline.

### Q12 — What happens to open requests?
They are right-censored: their eventual closure time is unknown. They remain available for operational scoring/monitoring but are excluded from supervised labels and are never labeled as negatives.

### Q13 — What are the model’s features?
Four numeric creation-time fields (`created_hour`, `created_weekday`, `created_month`, `created_is_weekend`) and five intake categories (`agency`, `complaint_type`, `borough`, `location_type`, `open_data_channel_type`).

### Q14 — How is the prediction-time boundary enforced?
The shared feature builder derives time values from creation date and checks an ordered nine-column schema. Post-creation fields are excluded from training and scoring.

### Q15 — Which fields are explicitly excluded?
Identifiers, closure/status/resolution fields, due date, elapsed duration, update text/timestamps, coordinates, ZIP codes, and exact address fields are not model inputs.

## Preparation and modeling

### Q16 — How are missing values handled?
The pipeline uses training-fitted preprocessing and known missing/unknown-category handling. The cleaning report separately records missingness and invalid dates rather than silently treating missing outcomes as success.

### Q17 — Are long-duration outliers deleted?
No. Valid long resolution durations are inspected and retained; they are meaningful operational extremes, not automatically errors.

### Q18 — Why use a chronological split?
It better reflects prediction on later cases and avoids training on future observations relative to test records.

### Q19 — Why group identical creation timestamps?
Requests created at the exact same timestamp are kept together so tied records cannot leak across adjacent temporal partitions or CV folds.

### Q20 — What is the selected estimator?
A `HistGradientBoostingClassifier` inside a serialized scikit-learn preprocessing/model `Pipeline`.

### Q21 — Why save the complete pipeline?
It keeps preprocessing, fitted category vocabularies, and the estimator together, making inference consistent with training and allowing unknown categories to be handled.

### Q22 — How were candidate models selected?
The workflow compares a majority baseline and several classifier variants, selects using validation-period average precision, and reserves the later chronological test period for final reporting.

### Q23 — Why report average precision / PR-AUC?
It summarizes precision-recall ranking and is informative when the positive class is less common than the negative class.

### Q24 — Why also report ROC-AUC?
It describes ranking discrimination across false-positive rates and offers a complementary view, but it does not replace precision/recall at an operating threshold.

### Q25 — Why use F1?
F1 summarizes precision and recall at a selected threshold when both missed positives and unnecessary alerts matter; it does not encode operational costs by itself.

### Q26 — How was the decision threshold chosen?
The reported F1 threshold, 0.2983, was selected on validation data, not tuned on the held-out test set.

### Q27 — What are the held-out results?
On 7,443 later-period test rows, average precision is 0.6009, ROC-AUC 0.9592, and F1 0.5408 at the validation-selected threshold.

### Q28 — What is the held-out confusion matrix?
At that threshold it is TN=6,879, FP=187, FN=168, and TP=209. The consequences depend on staffing and the intended use; it is not an automatic dispatch rule.

### Q29 — Are these scores calibrated probabilities?
No. The saved model was not calibrated; outputs are uncalibrated scores used for ranking and threshold analysis.

### Q30 — Why include Brier score and ECE then?
They are probability-quality diagnostics on the model’s current outputs, not proof of calibration. Their interpretation is explicitly qualified, and the UI does not label the output as calibrated probability.

## Explainability and governance

### Q31 — What does SHAP explain here?
It attributes changes in the fitted model’s output to input features relative to a background distribution and helps inspect individual or global model behavior.

### Q32 — Does a positive SHAP value cause a delay?
No. It indicates association with a higher model output for that prediction under the fitted model; it does not establish a causal mechanism.

### Q33 — What are local reason codes?
They are the leading per-case SHAP contributors, surfaced as review cues so an analyst can inspect the intake context behind a model score.

### Q34 — Does the counterfactual optimizer prescribe dispatch actions?
No. The dataset has no recorded intervention/treatment outcomes or causal design, so the function returns a governance limitation rather than fabricating a reduction in risk.

### Q35 — What does an OOD warning mean?
The input contains an unseen/rare category or sparse joint combination relative to training support. It is a reason for extra review, not a calibrated anomaly probability.

### Q36 — How is drift measured?
Numeric features and model scores are compared using fixed-bin PSI, while categorical distributions use total variation distance. The reference is built from the training partition.

### Q37 — Does critical drift prove the model is failing?
No. It indicates a distribution shift under descriptive thresholds. It does not prove degraded accuracy or trigger retraining by itself.

### Q38 — Is the equity audit a fairness certification?
No. Borough and agency slices are descriptive comparisons that may reflect case mix, data coverage, or operational capacity. They do not establish fairness or parity.

### Q39 — How does the project limit privacy exposure?
The public report contains aggregates, model inputs omit exact location/identifiers, and raw data, student IDs, names, and the private report are excluded from public artifacts.

### Q40 — Is the AI assistant generative?
No. It is a deterministic offline parser and local analytics interface for supported questions; it does not call an LLM or require an API key.

## Product and limitations

### Q41 — What can the operations queue do?
It validates and scores supported records, sorts them by uncalibrated score, shows reason-code/support cues, and exports constrained batch results for human review.

### Q42 — What does the threshold slider change?
It changes the classification/queue operating point and the displayed trade-off. It does not change model training or turn a score into a probability.

### Q43 — What is the notebook’s purpose?
It provides an executed, auditable top-to-bottom explanation of the actual data and model workflow, including the six-point defense rubric and limitations.

### Q44 — What is the most important limitation?
The target is not an official SLA and the deterministic sample does not establish citywide or future-period performance. The score is also uncalibrated.

### Q45 — What would be required before operational deployment?
Authoritative resolution goals, representative temporal validation, calibration and subgroup reliability studies, privacy/security review, human-factors testing, monitored integration, and ethically governed evidence about interventions.
