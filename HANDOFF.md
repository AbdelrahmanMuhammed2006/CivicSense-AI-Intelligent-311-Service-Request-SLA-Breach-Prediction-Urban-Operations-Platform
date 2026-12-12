# Handoff

**Project:** CivicSense AI, Idea 03: NYC 311 service-request resolution-risk research prototype.

**Working state:** The dark-first command platform, retrained HGB pipeline, grounded local assistant, Reports Center, calibration diagnostics, PyDeck map, and consolidated public guide are under the final master transformation. Audit/design documents are in `docs/audit/` and `docs/design/`.

**Verified:** The target is a research benchmark of more than 30 calendar days to closure, not an official SLA. The sample has 53,000 rows, 49,623 eligible resolved outcomes, and 3,377 right-censored open outcomes. The selected HistGradientBoosting model achieved test average precision 0.601 and recall 0.554 on 7,443 chronological test records; scores remain uncalibrated. Identical creation timestamps are kept in a single split/CV fold. The Reports Center filters real loaded records and provides aggregate-only PDF/CSV exports. The assistant uses local-only intent/entity matching and computes sample answers; it is not a generative LLM. Latest validation passed 18 tests, Ruff, all 12 AppTest routes, live HTTP health, assistant/report interactions, EDA regeneration, model retraining, and guide/PDF/ZIP checks.

**Important files:** `README.md`, `docs/CivicSense_AI_Complete_Guide.md`, `PROJECT_STATUS.md`, `TASKS.md`, `src/civicsense/assistant.py`, `src/civicsense/reporting.py`, `app.py`, `scripts/build_delivery.py`, `models/civicsense_pipeline.joblib`, `reports/generated/`.

**Current deliverables:** One complete public guide in Markdown and an 11-page PDF under `docs/`; internal implementation audit/design documents under `docs/audit/` and `docs/design/`; a private academic report/team information under ignored `private_submission/`; and root-level `CivicSense_AI_Final_Delivery.zip`. Raw data, virtual environment, Git metadata, audit/design docs, and secrets are excluded from the public ZIP.

**Current blocker:** None.

**Latest stable checkpoint:** `300e48208c7659e1bb5aa8f5756cfd29bc8eb9f3` is pushed to `origin/main`.

**Next exact actions:** None for the requested enhancement. Follow `docs/CivicSense_AI_Complete_Guide.md` to install, acquire a fresh sample, train, and run locally. Hosting remains deferred.

**Do not repeat:** Do not download the full NYC dataset; do not label unresolved requests negative; do not use `due_date` as resolution SLA; do not expose student IDs outside the local private package; do not claim calibration, citywide representativeness, hosted deployment, or a generative AI agent.
