# Handoff

**Project:** CivicSense AI, Idea 03: NYC 311 service-request resolution-risk research prototype.

**Working state:** The enhanced dashboard, grounded local assistant, Reports Center, and consolidated public guide are committed and pushed. The final ZIP is local and Git-ignored.

**Verified:** The target is a research benchmark of more than 30 calendar days to closure, not an official SLA. The sample has 53,000 rows, 49,623 eligible resolved outcomes, and 3,377 right-censored open outcomes. The selected HistGradientBoosting model achieved test average precision 0.601 and recall 0.554 on 7,443 chronological test records; scores are uncalibrated. Identical creation timestamps are kept in a single split/CV fold. The Reports Center filters real loaded records and provides aggregate-only PDF/CSV exports. The assistant enhancement uses local-only natural-language intent/entity matching and computes answers from sample data; it is not a generative LLM. Latest full validation passed 18 tests, Ruff, all 12 routes, an assistant query, report-filter interaction, guide/PDF checks, and ZIP exclusions.

**Important files:** `README.md`, `docs/CivicSense_AI_Complete_Guide.md`, `PROJECT_STATUS.md`, `TASKS.md`, `src/civicsense/assistant.py`, `src/civicsense/reporting.py`, `app.py`, `scripts/build_delivery.py`, `models/civicsense_pipeline.joblib`, `reports/generated/`.

**Current deliverables:** One complete public guide in Markdown and a generated nine-page PDF under `docs/`; a private academic report/team information under ignored `private_submission/`; and root-level `CivicSense_AI_Final_Delivery.zip`. Raw data, virtual environment, Git metadata, and secrets are excluded from the ZIP.

**Current blocker:** None.

**Latest stable checkpoint:** `9dd8dac1833dbd1b2344acd68e2c4578c5a66fa5` is pushed to `origin/main`.

**Next exact actions:** None for the requested enhancement. Follow `docs/CivicSense_AI_Complete_Guide.md` to install, acquire a fresh sample, train, and run locally. Hosting remains deferred.

**Do not repeat:** Do not download the full NYC dataset; do not label unresolved requests negative; do not use `due_date` as resolution SLA; do not expose student IDs outside the local private package; do not claim calibration, citywide representativeness, hosted deployment, or a generative AI agent.
