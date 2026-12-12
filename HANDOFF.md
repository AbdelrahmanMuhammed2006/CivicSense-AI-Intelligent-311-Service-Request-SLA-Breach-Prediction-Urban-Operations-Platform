# Handoff

**Project:** CivicSense AI, Idea 03: NYC 311 service-request resolution-risk research prototype.

**Working state:** The public-safe baseline and P1 in-app Reports Center are committed and pushed to `origin/main`. Public PDF deliverables and the private final ZIP have been regenerated. The ZIP is local and Git-ignored. Student information and private PDF remain in ignored `private_submission/`.

**Verified:** The target is a research benchmark of more than 30 calendar days to closure, not an official SLA. The sample has 53,000 rows, 49,623 eligible resolved outcomes, and 3,377 right-censored open outcomes. The selected HistGradientBoosting model achieved test average precision 0.601 and recall 0.554 on 7,443 chronological test records; scores are uncalibrated. Identical creation timestamps are kept in a single split/CV fold. The Reports Center filters real loaded records and provides aggregate-only PDF/CSV exports. The latest full builder run passed 14 tests, Ruff, all 12 AppTest routes, a date-filter interaction, PDF checks, and ZIP integrity/exclusion checks.

**Important files:** `README.md`, `PROJECT_STATUS.md`, `TASKS.md`, `docs/METHODOLOGY.md`, `docs/ACADEMIC_COMPLIANCE.md`, `src/civicsense/`, `app.py`, `scripts/build_delivery.py`, `docs/submission/`, `models/civicsense_pipeline.joblib`, `reports/generated/`.

**Current deliverables:** Seven public PDFs under `docs/submission/`; `private_submission/CivicSense_AI_Private_Project_Report.pdf`; root-level `CivicSense_AI_Final_Delivery.zip`. Raw data, virtual environment, Git metadata, and secrets are excluded from the ZIP.

**Current blocker:** None. The Reports Center, delivery rebuild, and GitHub push are verified.

**Latest stable checkpoint:** Current verified `main` HEAD is pushed to `origin/main`; run `git log -1` for the exact commit.

**Next exact actions:** None required for the local academic deliverable. Optional hosting remains deferred.

**Do not repeat:** Do not download the full NYC dataset; do not label unresolved requests negative; do not use `due_date` as resolution SLA; do not expose student IDs outside the local private package; do not claim calibration, citywide representativeness, hosted deployment, or a generative AI agent.
