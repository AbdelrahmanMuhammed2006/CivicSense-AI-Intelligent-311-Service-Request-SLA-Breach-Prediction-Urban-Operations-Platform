# Academic Requirements Gap Analysis

**Primary sources:** User-supplied ML Project Requirements and 50 Real-World ML Project Ideas, Idea 03. No separate SRS/rubric is present in the repository.

| Requirement | Existing implementation | Evidence | Gap | Required fix | Final verification |
|---|---|---|---|---|---|
| Real-world problem and intended user | Civic 311 resolution-risk prototype | `app.py`, unified guide | Operational claims must remain limited | Preserve decision-support caveats | Verified |
| Official real dataset | NYC `erm2-nwe9` bounded API acquisition | Ingestion module and manifest | Metadata/terms should remain reviewed | Add acquisition/last-refresh status to UI | Verified |
| Data quality and cleaning | Missingness, duplicates, invalid dates, right-censoring | Data module/tests/quality JSON | Quality page could be more visual and multivariate | Add polished quality view | Implemented |
| Univariate EDA | Histograms, distributions, counts | EDA script and generated figures | Not explicitly labeled or documented as a complete named section | Add explicit univariate summary to EDA artifact/UI | Pending |
| Bivariate EDA | Group benchmark rates and weekday/category/borough comparisons | EDA script | Statistical uncertainty or support thresholds can be stronger | Add support and confidence context | Implemented/needs improvement |
| Multivariate EDA | Partially inferable from model comparisons | Feature matrix and model/SHAP | No dedicated multivariate EDA report | Add correlation/interaction/subgroup summary with safe interpretation | Pending |
| Appropriate preprocessing | Numeric scaling and categorical unknown-safe encoding | Pipeline and tests | Unknown-category handling should be surfaced | Add preprocessing metadata and UI explanation | Verified |
| Chronological split | Timestamp-safe outer and CV splits | Train module/tests | Correct; require both classes and minimum partition support | Add split diagnostics | Verified |
| At least 3 algorithms | Baseline, logistic, extra trees, HGB and tuned logistic | Metrics comparison | Baseline plus 4 candidate implementations are present | Preserve full comparison | Verified |
| Hyperparameter tuning | Logistic grid tuning with AP | Train module/metadata | Tuning scope is defensible but not every algorithm tuned | Document why tuning scope is limited | Verified |
| Suitable validation | Temporal validation and untouched test | Train module/metadata | Calibration and subgroup uncertainty remain limited | Add calibration/subgroup view | Needs improvement |
| Calibration | Measured but not enabled | Brier score, ECE, and reliability bins are in test metrics and the Model Observatory | Raw scores remain explicitly uncalibrated; no probability calibration is deployed | Continue only with measured recalibration and a fresh holdout | Implemented for diagnostics |
| Metrics and error analysis | Accuracy, precision, recall, F1, ROC AUC, AP, confusion matrix, FP/FN | Model metrics and app | Core metrics exist | Improve visual matrix and threshold comparison | Verified/needs improvement |
| Reliability and limitations | Strong caveats across app/docs | Unified guide/status/issues | Academic report should explicitly mention retraining/freshness | Add model freshness/version metadata | Needs improvement |
| Global SHAP | Permutation SHAP global importance | Explainability module/UI/report | Real, but app requires manual recomputation | Add cached/precomputed evidence mode | Implemented/needs improvement |
| Local SHAP | Case/prediction reasons | Explainability module/UI/tests | Real; no waterfall-style visualization | Add richer local impact view | Implemented/needs improvement |
| Plain-language explanations | XAI captions and assistant | App and guide | Some responses could be more structured | Improve explanation cards | Needs improvement |
| Streamlit app | Twelve routes and real data/model | AppTest and live server | Premium visual consistency incomplete | Complete dark-first design system | Needs improvement |
| Saved reloadable pipeline | Joblib pipeline | Load/prediction tests | Pipeline reload verified | Add artifact health/version UI | Verified |
| Prediction interface | Studio, batch, queue, case | App | Good | Improve guided validation and output | Implemented/needs improvement |
| Reproducible execution | Requirements, setup guide, scripts | Repository | Build must stay synchronized | Consolidate and enforce automated build | Verified |
| Documentation and deliverables | Unified guide, private report, status docs | Delivery builder | Previous public docs were removed appropriately | Improve audit/design/compliance docs | In progress |
