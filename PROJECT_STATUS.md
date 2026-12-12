# Project Status

**Objective:** Deliver CivicSense AI, a reproducible NYC 311 service-request resolution-risk research prototype aligned with Idea 03.

**Current phase:** Final QA and delivery
**Current milestone:** Premium UI enhancement and release refresh
**Current task:** Run the final integrated checks, regenerate the PDF/ZIP, and publish the verified changes to the existing GitHub repository.

## Progress

- **Verified:** Reviewed the supplied academic requirements and Idea 03; no separate SRS or additional rubric was supplied.
- **Verified:** Inspected NYC Open Data metadata/API; `due_date` is an expected update date, not treated as a resolution deadline.
- **Verified:** Retrieved a bounded 53,000-row sample from the official source; 49,623 resolved outcomes were eligible and 3,377 open outcomes were right-censored.
- **Verified:** Defined a 30-calendar-day research benchmark and leakage-safe intake feature contract.
- **Verified:** Completed measured EDA with three findings; trained a baseline and four classifier variants; selected HistGradientBoosting using validation average precision.
- **Verified:** Kept identical creation timestamps together in chronological train/validation/test partitions and time-series CV folds.
- **Verified:** Saved and reloaded the full preprocessing/model pipeline; generated actual global/local SHAP evidence.
- **Verified:** The local Streamlit app includes 12 pages, batch scoring/export, privacy-limited views, the enhanced local analytics assistant, and the Reports Center.
- **Verified at the preceding release:** `scripts/build_delivery.py` passed 18 tests, Ruff, AppTest startup/navigation across all 12 pages, an interactive date-filter check, both report download controls, and a grounded assistant query.
- **Verified:** Enhanced the dashboard with support-qualified portfolio signals, refreshed the application styling, and expanded the local assistant with natural-language borough/category filters, volume/rate comparisons, open-case ranking, aggregate evidence, and session-local chat. No external LLM or API is used.
- **Verified:** Consolidated user-facing project materials into `docs/CivicSense_AI_Complete_Guide.md`; the release builder generates one matching public PDF and removes the superseded individual manuals.
- **Verified at the preceding release:** One 11-page public complete guide PDF, its Markdown source, a seven-page private report copy, and a 51-file local delivery ZIP were generated; raw data and private files are absent from Git's public worktree.
- **Verified:** Retrained the HGB pipeline; HGB remains selected with test AP 0.6009, ROC AUC 0.9592, precision 0.5278, recall 0.5544, and F1 0.5408.
- **Verified:** Added measured Brier/ECE/reliability diagnostics and named univariate/bivariate/multivariate EDA summaries without enabling calibration.
- **Verified:** Added a reusable dark-first CivicSense shell, shared page/status components, themed Plotly charts, and PyDeck geospatial rendering.
- **Implemented:** Replaced radio navigation with grouped, numbered native buttons and a clear active state; added restrained gradients, focus/hover treatments, page transitions, reduced-motion handling, gradient primary actions, and narrow-viewport KPI wrapping.
- **Implemented:** Added a selectable, animated 3D closure-time terrain alongside the rounded point map. It aggregates only resolved source records into supported, rounded area/year cells. In the current local sample, 1,851 supported cells represent 42,707 resolved records across 2020–2024 and all five boroughs.
- **Verified:** The latest full release builder passes 20 tests, Ruff, all 12 AppTest routes, grouped-navigation click, 3D terrain route, point-map toggle, Reports Center filter/download controls, grounded assistant interaction, PDF checks, and ZIP integrity/exclusion checks. No model, target, or prediction contract changed.
- **Verified:** Master transformation commit `300e48208c7659e1bb5aa8f5756cfd29bc8eb9f3` was pushed to `origin/main`.
- **Verified:** Temporary local Streamlit server returned HTTP 200 `ok` and was stopped.
- **Verified:** Public-safe source, model, PDFs, and the Reports Center update are committed and pushed to the configured repository.
- **Verified:** Student IDs, raw data, private report, and local ZIP remain outside the public Git tree.
- **Verified:** Added the Reports Center with date/borough/complaint filters and aggregate-only PDF/CSV exports; focused serialization/filter tests and the full release builder pass. Feature commit `8222467` is on `origin/main`.

## Model and evidence snapshot

- Held-out chronological test: 7,443 records; accuracy 0.952, precision 0.528, recall 0.554, F1 0.541, ROC AUC 0.959, average precision 0.601.
- Validation-selected threshold: 0.2983. Scores are uncalibrated and not probabilities.
- Test confusion matrix: 6,879 true negatives, 187 false positives, 168 false negatives, 209 true positives.
- Three measured EDA findings and real permutation-SHAP global/local explanations are in `reports/generated/`.
- The sample is deterministic and not citywide-representative; the target is a research benchmark, not an official SLA.

## Remaining work and blockers

- **Verified:** Live browser preview at 819px confirmed the grouped navigation, responsive two-column KPI layout, and 3D terrain framing. This limited preview is documented; standard desktop/mobile, keyboard/screen-reader, formal accessibility, and cross-browser WebGL/PyDeck checks remain.
- **Deferred:** Hosted deployment, external generative AI/RAG, production monitoring, and official SLA integration.
- **Blocked:** None.
- **Known limitations:** See `KNOWN_ISSUES.md`; no hosted deployment, paid LLM, or official resolution SLA is claimed.
- **User action required:** None for this local release; GitHub credentials/permissions are respected.

## Release state

- **Tests:** 20 tests passed; Ruff passed; all 12 AppTest routes passed. The grouped navigation click, 3D terrain route, alternate point-map mode, Reports Center filtering/download controls, and grounded assistant interaction passed.
- **Delivery:** Unified public guide PDF regenerated (11 pages); local delivery ZIP contains 54 files and passed integrity/exclusion validation.
- **Git:** The main UI release `6ebb4b5d8db6300d061fea36015a84dd2763dea4` is pushed to `origin/main`; final responsive/3D framing refinements are verified locally and pending their small follow-up commit. Private report materials and local ZIP remain excluded from Git.
- **Last successful checkpoint:** `6ebb4b5d8db6300d061fea36015a84dd2763dea4` on `origin/main`.
- **Current risk:** Medium for any real-world operational use because the sample is non-random, scores are uncalibrated, and the 30-day target is not an official SLA.
- **Next exact actions:** Commit and push the verified responsive/3D framing refinements, update the handoff checkpoint, regenerate the local ZIP from final status, then publish the final management checkpoint.
