# Task Tracker

Statuses: Not Started · In Progress · Blocked · Implemented · Verified · Deferred · Not Required.

| ID | Task | Priority | Dependencies | Workstream | Relevant files | Acceptance criteria | Verification | Status |
|---|---|---|---|---|---|---|---|---|
| CS-01 | Inspect academic requirements and Idea 03 | P0 | None | Requirements | supplied PDFs, `docs/ACADEMIC_COMPLIANCE.md` | Requirements and idea accurately mapped | Reviewed both supplied documents | Verified |
| CS-02 | Inspect official dataset metadata and API | P0 | None | Data | `docs/METHODOLOGY.md`, `docs/DATA_DICTIONARY.md` | Provenance, fields, date definitions, and limitations recorded | Official metadata and API inspected | Verified |
| CS-03 | Acquire bounded official 311 sample | P0 | CS-02 | Data engineering | `src/civicsense/ingest.py`, `data/raw/` | Selected-column bounded acquisition with manifest; no raw data in release | Manifest records 53,000 rows, windows, fields, and retrieval time | Verified |
| CS-04 | Clean data and define resolved-only target | P0 | CS-03 | Data engineering | `src/civicsense/data.py` | Invalid, duplicate, and right-censored records handled; research benchmark explicit | Quality report and target tests; 49,623 resolved and 3,377 open | Verified |
| CS-05 | Prevent leakage and engineer intake-time features | P0 | CS-04 | Features | `src/civicsense/data.py`, `src/civicsense/config.py`, tests | Only creation-time features enter model | Feature contract and leakage tests | Verified |
| CS-06 | Produce EDA and three findings | P0 | CS-04 | Analysis | `scripts/run_eda.py`, `reports/generated/` | At least three measured findings with interpretation and relevance | Generated from real sample and included in report | Verified |
| CS-07 | Train, compare, tune, and test models chronologically | P0 | CS-05, CS-06 | Modeling | `src/civicsense/train.py`, model metadata | Baseline plus three distinct models; validation selection; untouched temporal test | Measured comparison, timestamp-grouped splits, holdout metrics | Verified |
| CS-08 | Save/reload final model pipeline | P0 | CS-07 | Modeling | `src/civicsense/predict.py`, `models/` | Complete preprocessing/model pipeline reloads consistently | Serialization and score-consistency test | Verified |
| CS-09 | Add global/local SHAP explanations | P0 | CS-08 | Explainability | `src/civicsense/explainability.py`, `scripts/run_shap_report.py` | Real aligned model explanations and limitations | Real SHAP report, figures, and tests | Verified |
| CS-10 | Build functional Streamlit operations app | P0 | CS-08, CS-09 | Product | `app.py` | Real-data dashboard, queue, case/prediction, evaluation, and quality views | AppTest startup/navigation across all 11 pages | Verified |
| CS-11 | Run automated tests and quality checks | P0 | CS-04, CS-07, CS-10 | QA | `tests/`, `pyproject.toml` | Relevant tests pass and lint is clean | 11 pytest tests, Ruff, and Streamlit route smoke check | Verified |
| CS-12 | Complete setup, methodology, compliance, and handoff docs | P0 | CS-06, CS-07, CS-10, CS-11 | Documentation | `README.md`, `docs/`, management files | Reproducible instructions and explicit limits | Updated and included in the delivery package | Verified |
| CS-13 | Implement grounded assistant and batch/export | P1 | CS-10 | Product | `app.py`, `src/civicsense/batch.py` | Local calculations and validated batch scoring; no fabricated outputs | App workflow tests and 11-page smoke check | Verified |
| CS-14 | Produce reports and verified delivery ZIP | P1 | CS-12 | Delivery | `scripts/build_delivery.py`, `docs/submission/` | Public PDFs and local private package; no raw data/secrets in ZIP | PDF page/privacy checks; ZIP test and exclusions | Verified |
| CS-15 | Commit and push public-safe release | P0 | CS-11, CS-12, CS-14 | Release | GitHub repository | Changes committed and pushed without private information or raw data | Public-safe release commit confirmed on `origin/main` | Verified |
| CS-16 | Inspect/add separate SRS or other rubric | P1 | CS-01 | Requirements | source inventory, `docs/` | Missing source tracked; do not assume one exists | No separate SRS/rubric supplied or found | Not Required |
| CS-17 | Configure hosted deployment | P2 | CS-10, CS-12 | Deployment | `docs/` | Deploy only with authorization and verified launch | Deferred; no hosting requested or configured | Deferred |
