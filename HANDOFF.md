# Handoff

**Project:** CivicSense AI, Idea 03: NYC 311 service-request resolution-risk research prototype.

**Working state:** The official-data sample, trained pipeline, Streamlit app, documentation, public PDF deliverables, and private final ZIP have been generated. The ZIP is local and Git-ignored. The student information and private PDF remain in the Git-ignored `private_submission/` folder.

**Verified:** The target is a research benchmark of more than 30 calendar days to closure, not an official SLA. The sample has 53,000 rows, 49,623 eligible resolved outcomes, and 3,377 right-censored open outcomes. The selected HistGradientBoosting model achieved test average precision 0.601 and recall 0.554 on 7,443 chronological test records; scores are uncalibrated. Identical creation timestamps are kept in a single split/CV fold. Eleven tests passed, Ruff passed, and all 11 Streamlit routes passed AppTest.

**Important files:** `README.md`, `PROJECT_STATUS.md`, `TASKS.md`, `docs/METHODOLOGY.md`, `docs/ACADEMIC_COMPLIANCE.md`, `src/civicsense/`, `app.py`, `scripts/build_delivery.py`, `docs/submission/`, `models/civicsense_pipeline.joblib`, `reports/generated/`.

**Current deliverables:** Seven public PDFs under `docs/submission/`; `private_submission/CivicSense_AI_Private_Project_Report.pdf`; root-level `CivicSense_AI_Final_Delivery.zip`. Raw data, virtual environment, Git metadata, and secrets are excluded from the ZIP.

**Current blocker:** None. PDF and ZIP checks passed, student IDs were absent from public PDFs and source files, raw data was excluded, and a temporary Streamlit server returned HTTP 200 `ok`. The remaining step is a reviewed public-safe commit and ordinary push if the configured GitHub account has permission.

**Latest stable commit:** None; public-safe changes have not yet been committed.

**Next exact actions:** Review the staged diff and sensitive-file status, commit with the required Co-authored-by trailer, push without force, and confirm the remote result.

**Do not repeat:** Do not download the full NYC dataset; do not label unresolved requests negative; do not use `due_date` as resolution SLA; do not expose student IDs outside the local private package; do not claim calibration, citywide representativeness, hosted deployment, or a generative AI agent.
