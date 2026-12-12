# Project Status

**Objective:** Deliver CivicSense AI, a reproducible NYC 311 service-request resolution-risk research prototype aligned with Idea 03.

**Current phase:** QA and delivery
**Current milestone:** Ship the verified Reports Center update
**Current task:** Review the final change set and publish the verified continuation.

## Progress

- **Verified:** Reviewed the supplied academic requirements and Idea 03; no separate SRS or additional rubric was supplied.
- **Verified:** Inspected NYC Open Data metadata/API; `due_date` is an expected update date, not treated as a resolution deadline.
- **Verified:** Retrieved a bounded 53,000-row sample from the official source; 49,623 resolved outcomes were eligible and 3,377 open outcomes were right-censored.
- **Verified:** Defined a 30-calendar-day research benchmark and leakage-safe intake feature contract.
- **Verified:** Completed measured EDA with three findings; trained a baseline and four classifier variants; selected HistGradientBoosting using validation average precision.
- **Verified:** Kept identical creation timestamps together in chronological train/validation/test partitions and time-series CV folds.
- **Verified:** Saved and reloaded the full preprocessing/model pipeline; generated actual global/local SHAP evidence.
- **Verified:** The local Streamlit app includes 12 pages, batch scoring/export, privacy-limited views, a deterministic local analytics assistant, and the Reports Center.
- **Verified:** `scripts/build_delivery.py` passed all 14 tests, Ruff, AppTest startup/navigation across all 12 pages, and an interactive date-filter check that changed the matching request count while retaining both download controls.
- **Verified:** Seven public PDFs, a seven-page private report copy, and a 61-file local delivery ZIP were generated; raw data and private files are absent from Git's public worktree.
- **Verified:** Temporary local Streamlit server returned HTTP 200 `ok` and was stopped.
- **Verified:** Public-safe source, model, and PDFs were committed and pushed to the configured repository; remote `main` matched the local commit.
- **Verified:** Student IDs, raw data, private report, and local ZIP remain outside the public Git tree.
- **Verified:** Added the Reports Center with date/borough/complaint filters and aggregate-only PDF/CSV exports; focused serialization/filter tests and the full release builder pass.

## Model and evidence snapshot

- Held-out chronological test: 7,443 records; accuracy 0.952, precision 0.528, recall 0.554, F1 0.541, ROC AUC 0.959, average precision 0.601.
- Validation-selected threshold: 0.2983. Scores are uncalibrated and not probabilities.
- Test confusion matrix: 6,879 true negatives, 187 false positives, 168 false negatives, 209 true positives.
- Three measured EDA findings and real permutation-SHAP global/local explanations are in `reports/generated/`.
- The sample is deterministic and not citywide-representative; the target is a research benchmark, not an official SLA.

## Remaining work and blockers

- **Remaining:** Review the final change set, then commit and push the verified Reports Center update.
- **Blocked:** None.
- **Known limitations:** See `KNOWN_ISSUES.md`; no hosted deployment, paid LLM, or official resolution SLA is claimed.
- **User action required:** None.

## Release state

- **Tests:** 14 tests passed; Ruff passed; all 12 AppTest routes passed, including a date-filter interaction and checks for both report download controls.
- **Git:** Baseline release is committed and pushed on `main`; the verified Reports Center continuation is not yet committed.
- **Last successful checkpoint:** Baseline commit `3f13613f8e106e932cdfd175b17a6623f677ca13` on `origin/main`; the continuation has now passed the full delivery builder.
- **Current risk:** Medium for any real-world operational use because the sample is non-random, scores are uncalibrated, and the 30-day target is not an official SLA.
- **Next exact actions:** Review privacy-sensitive report outputs and the final diff; commit and push the verified update.
