# CivicSense AI Handoff

## Project

CivicSense AI is an NYC 311 service-request SLA-breach-risk research platform for Idea 03. The target is a valid resolved closure more than 30 calendar days after request creation; this is a project benchmark, not an official NYC SLA. Open cases are right-censored and are not assigned fabricated labels.

## Final state

- The ten-workspace Streamlit command center, modular prediction/XAI/batch/reporting/assistant package, drift monitor, executed end-to-end notebook, documentation/report suite, offline mobile companion, launchers, and sanitized delivery ZIP are complete.
- The original saved pipeline remains `Pipeline(ColumnTransformer, HistGradientBoostingClassifier)` with nine creation-time features. It was not retrained or replaced.
- Two requested public GitHub checkpoints were published: `c8d0fb953403b044f2f3a121789625300566984b` (AI/command center) and `372cc962511abf34ab0a8bb26316d540643cccfb` (final deliverables). Remote `main` matched the latter after the push.
- The ZIP excludes raw/private roster materials. Public reports and archive were checked for private student names/IDs. The local-only private report remains under ignored `private_submission/`.

## Validation already completed

- `python scripts/build_delivery.py`: 26 tests passed, Ruff passed, AppTest passed for 10 workspaces and 16 routes, archive and privacy checks passed.
- All eight notebook code cells executed without errors.
- Mobile JavaScript syntax, queue/filter/search browser interactions, and viva search passed.
- `pip check`, `sh -n run_app.sh`, and `make -n app` passed.
- Windows launcher started successfully and its Streamlit health endpoint returned HTTP 200 on fallback port 8502; the launched server was stopped afterward.

## Important files

- `app.py`, `src/civicsense/`, `assets/command_center.css`, `.streamlit/config.toml`: application and AI capabilities.
- `models/civicsense_pipeline.joblib`, `models/metadata/`: original pipeline and model/reference metadata.
- `scripts/build_notebook.py`, `notebooks/CivicSense_AI_End_to_End_Pipeline.ipynb`: notebook generator and executed notebook.
- `scripts/build_delivery.py`: validation, reports, privacy checks, and sanitized ZIP generation.
- `mobile_web/index.html`: offline mobile companion.
- `docs/`: methodology, governance, provenance, viva, report, and architecture documents.
- `PROJECT_STATUS.md`, `TASKS.md`, `ROADMAP.md`, `DECISIONS.md`, `CHANGELOG.md`, `KNOWN_ISSUES.md`: project-control records.

## Next actions / do not repeat

- No implementation, testing, packaging, or requested GitHub publication work remains.
- Do not retrain the saved model, reinterpret its scores as calibrated probabilities, present the 30-day project benchmark as an official SLA, claim causal SHAP effects, or treat action counterfactuals as estimated impact.
- Physical-device testing, formal accessibility validation, independent production/security review, and future-period validation remain future limitations only.
