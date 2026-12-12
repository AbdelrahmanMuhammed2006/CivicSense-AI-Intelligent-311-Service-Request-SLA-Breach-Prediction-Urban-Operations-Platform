# Academic Compliance Matrix

Primary sources: the supplied **Machine Learning Project Requirements** and **50 Real-World Machine Learning Project Ideas**, Idea 03, “311 Service Request SLA-Breach Risk.” No separate SRS or additional rubric was supplied.

| Requirement | Implementation / evidence | Status | Limitation or verification |
|---|---|---|---|
| Define a real problem, intended users, objectives, output, and success criteria | `README.md`, `docs/METHODOLOGY.md`, `docs/USER_GUIDE.md`, Streamlit app | Verified | Decision-support research prototype; not deployed to NYC operations |
| Use the real official NYC 311 data source and document provenance | `src/civicsense/ingest.py`, retrieval manifest, `docs/REFERENCES.md` | Verified | Metadata does not expose a license ID; review terms before redistribution |
| Inspect records, columns, types, missing values, duplicates, and invalid dates | `reports/generated/data_quality.json`, Data Quality page | Verified | 53,000-row bounded sample, not the full dataset |
| Define target correctly and address unresolved/right-censored outcomes | `src/civicsense/data.py`, `docs/METHODOLOGY.md` | Verified | More than 30 calendar days is a research benchmark, not an official SLA; 3,377 open outcomes excluded |
| Prevent leakage and fit preprocessing on training data only | Feature contract, scikit-learn Pipeline, unit tests | Verified | Uses only creation-time calendar fields and intake-time categories |
| Produce meaningful EDA and at least three evidence-backed findings | `scripts/run_eda.py`, `reports/generated/EDA_FINDINGS.md`, report figures | Verified | Descriptive and sample-dependent, not causal |
| Engineer features and handle unknown/rare categories | `src/civicsense/data.py`, `src/civicsense/train.py` | Verified | Rare groups may not generalize; unknown categories are safely ignored |
| Use chronological train/validation/test splits and time-aware CV | `src/civicsense/train.py`, model metadata, split regression test | Verified | Identical timestamps are kept together; partitions are approximately 70/15/15 |
| Compare baseline and at least three distinct classifiers; tune appropriately | Validation comparison includes majority baseline, Logistic Regression, Extra Trees, HistGradientBoosting, and tuned Logistic Regression | Verified | HistGradientBoosting selected by validation average precision |
| Evaluate with classification metrics, confusion matrix, and error analysis | `reports/generated/model_metrics.json`, Model Evaluation page | Verified | Test AP 0.601, precision 0.528, recall 0.554; scores are uncalibrated |
| Save/reload complete preprocessing and model pipeline | `models/civicsense_pipeline.joblib`, `tests/test_model.py` | Verified | Reload test checks score consistency |
| Provide global/local explainability and interpretation limits | `src/civicsense/explainability.py`, SHAP report, Explainability Lab | Verified | Real SHAP; attribution is not causality |
| Build a working Streamlit application connected to actual data/model | `app.py`, AppTest route and interaction check | Verified | All 12 routes passed; Reports Center date filter changed the matching count and retained both download controls |
| Implement batch prediction and supported local analytics assistant | Batch Center and Grounded Analytics Assistant | Implemented | Assistant is deterministic, not LLM/agentic; CSV size/schema limits apply |
| Provide queue, case investigation, map, model evaluation, data-quality, and report views | Streamlit pages and `src/civicsense/reporting.py` | Verified | Map is sample/NYC-only; explorer limits displayed results; report exports are aggregate-only and omit request identifiers, addresses, and coordinates |
| Complete setup, methodology, architecture, data dictionary, references, tests, and handoff | `README.md`, `docs/`, project-control files | Verified | Clean-environment reproduction has not been independently repeated |
| Produce written report, code explanation, setup guide, testing report, demo guide, and compliance matrix | `docs/submission/` and `scripts/build_delivery.py` | Verified | Generated directly from current local evidence |
| Add hosted generative AI, RAG, multi-agent orchestration, deployment, and monitoring | Not included in the mandatory local prototype | Deferred | No paid provider authorization, hosting, or RAG source index configured |

Generated public PDFs and the private academic report copy are kept separately. The private report and team information are excluded from Git and included only in the local, ignored delivery ZIP.
