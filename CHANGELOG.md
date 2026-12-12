# Changelog

## 2026-12-12
- Replaced the sidebar radio with grouped, numbered native page buttons, a distinct active state, visible focus, and gradient primary actions; removed the radio selection circles.
- Added restrained page transitions, hover feedback, and reduced-motion handling without adding UI dependencies.
- Added a borough-filtered Plotly 3D closure-time terrain with rounded area/year aggregation, minimum sample support, hover details, and an interactive creation-year animation; kept the privacy-rounded PyDeck point map available.
- Added focused 3D aggregation tests and extended the release AppTest to click navigation and switch map visualization modes.
- Updated the unified guide, academic gap analysis, implementation audit, design system, component inventory, and delivery-management records to distinguish implemented bonus work from remaining browser accessibility/responsive verification.
- Used a live browser preview to correct narrow-viewport KPI wrapping and 3D terrain aspect ratio; recorded the limited 819px visual check and remaining accessibility/mobile QA.
- Inspected the two supplied academic PDFs and captured the Idea 03 and rubric requirements.
- Confirmed the specified GitHub repository was empty and cloned it locally.
- Inspected the official NYC 311 dataset metadata and verified live API access.
- Recorded that the dataset's `due_date` is an expected update date, not necessarily a resolution deadline.
- Acquired and audited a bounded 53,000-row real-data sample; excluded 3,377 unresolved/right-censored outcomes from supervised training.
- Trained and evaluated a baseline and four classifier variants with chronological timestamp-grouped splits; selected HistGradientBoosting using validation average precision.
- Built the local Streamlit platform, batch prediction/export, deterministic analytics assistant, and real global/local SHAP explanations.
- Added timestamp-preserving time-series CV after auditing split-boundary behavior.
- Generated the project report, code explanation, setup guide, testing report, academic compliance PDF, technology summary, demo guide, private report, and final local ZIP.
- Added a delivery builder that runs pytest, Ruff, and an AppTest smoke check for all 11 routes before regenerating artifacts.
- Committed the public-safe implementation as `3f13613f8e106e932cdfd175b17a6623f677ca13` and verified it on `origin/main`; raw data, the private submission, and the delivery ZIP remain untracked and ignored.
- Added the filtered Reports Center with aggregate-only PDF/CSV exports and focused unit tests.
- Verified the complete delivery build: 14 tests, Ruff, all 12 AppTest routes, an interactive date-filter check, generated PDF checks, and a 61-file ZIP integrity/exclusion check.
- Committed the Reports Center as `8222467` and pushed it to `origin/main`; finalized project status and handoff records.
- Refreshed the Streamlit visual system and dashboard portfolio signals; expanded the local assistant with natural-language entity filtering, supported aggregate analysis, evidence tables, and session-local chat without an external model.
- Replaced the separate public user, methodology, architecture, data dictionary, source, compliance, and submission manuals with one maintained complete guide; the delivery builder creates one linked PDF and includes both formats in the private ZIP.
- Final verification passed: 18 tests, Ruff, all 12 routes, an assistant benchmark query, Reports Center filter/download checks, an 11-page searchable guide PDF, and a 51-file integrity-checked ZIP.
- Added a dark-first CivicSense UI shell, shared status/page components, themed Plotly charts, and a PyDeck map.
- Retrained the chronological HGB pipeline and added measured Brier/ECE/reliability diagnostics plus named multivariate EDA evidence.
- Published the enhanced application and consolidated guide in commit `9dd8dac1833dbd1b2344acd68e2c4578c5a66fa5`; updated the handoff and release status.
- Published the master transformation in `300e48208c7659e1bb5aa8f5756cfd29bc8eb9f3`: dark-first CivicSense shell, PyDeck map, calibration diagnostics, expanded EDA, implementation/academic/design audits, and visual QA report.
