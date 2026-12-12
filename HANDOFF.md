# Handoff

**Project:** CivicSense AI — Idea 03, NYC 311 service-request resolution-risk research prototype.

**Current state:** Ten-workspace command center and AI governance changes are pushed. The executed notebook, public/private academic report outputs, project documentation, mobile companion, launchers, and sanitized delivery ZIP are generated and validated; final checkpoint #2 is still pending.

**Core methodology:** The target is resolved closure strictly later than creation + 30 calendar days, not an official NYC SLA. Open requests are right-censored. The saved model is a preprocessing + HistGradientBoosting pipeline with nine creation-time features. Its scores are uncalibrated. SHAP is associational, and no causal operational counterfactual is supported.

**Verified:** 26 pytest tests; Ruff; AppTest for all 10 workspaces/16 routes and key interactions; 8 executed notebook code cells; mobile browser queue and viva search; Windows launcher health endpoint; POSIX shell and Make checks; public report generation; private roster scan; 80-member ZIP CRC/privacy validation.

**Important files:** `app.py`; `src/civicsense/{predict,drift,assistant,explainability,ui}.py`; `assets/command_center.css`; `models/metadata/{model_metadata,drift_reference,ood_reference_stats}.json`; `notebooks/CivicSense_AI_End_to_End_Pipeline.ipynb`; `scripts/build_delivery.py`; `mobile_web/index.html`; `PROJECT_STATUS.md`; `TASKS.md`.

**Current blocker:** None.

**Last pushed checkpoint:** `c8d0fb9` on `origin/main` (AI governance and command center). The final public-safe package is not yet pushed.

**Next exact actions:** Rerun `python scripts/build_delivery.py` after latest status/decision/handoff edits; verify ZIP and public report outputs; commit the final package, including the sanitized ZIP; push checkpoint #2; confirm `origin/main` and clean `git status`; update the release state.

**Do not repeat:** Do not download the full NYC dataset; do not label unresolved requests negative; do not use `due_date` as the resolution SLA; do not retrain/replace the saved model without a separate evaluation; do not publish private roster data or raw records; do not claim calibration, citywide representativeness, causality, official SLA status, hosted deployment, or generative AI.
