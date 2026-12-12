# Project Status

**Objective:** Deliver CivicSense AI, a reproducible NYC 311 service-request resolution-risk research prototype aligned with Idea 03.

**Current phase:** Git release
**Current milestone:** Final evidence package generated and privacy/archive checks passed
**Current task:** Stage and inspect public-safe files, then commit and push without bypassing GitHub permissions.

## Progress

- **Verified:** Reviewed the supplied academic requirements and Idea 03; no separate SRS or additional rubric was supplied.
- **Verified:** Inspected NYC Open Data metadata/API; `due_date` is an expected update date, not treated as a resolution deadline.
- **Verified:** Retrieved a bounded 53,000-row sample from the official source; 49,623 resolved outcomes were eligible and 3,377 open outcomes were right-censored.
- **Verified:** Defined a 30-calendar-day research benchmark and leakage-safe intake feature contract.
- **Verified:** Completed measured EDA with three findings; trained a baseline and four classifier variants; selected HistGradientBoosting using validation average precision.
- **Verified:** Kept identical creation timestamps together in chronological train/validation/test partitions and time-series CV folds.
- **Verified:** Saved and reloaded the full preprocessing/model pipeline; generated actual global/local SHAP evidence.
- **Verified:** Implemented the 11-page local Streamlit app, batch scoring/export, privacy-limited views, and deterministic local analytics assistant.
- **Verified:** `scripts/build_delivery.py` ran 11 tests, Ruff, AppTest startup/navigation across all 11 pages, PDF page/privacy checks, and ZIP integrity/exclusion checks.
- **Verified:** Seven public PDFs, a seven-page private report copy, and a 61-file local delivery ZIP were generated; raw data and private files are absent from Git's public worktree.
- **Verified:** Temporary local Streamlit server returned HTTP 200 `ok` and was stopped.
- **In progress:** Stage/review public-safe changes, then commit and push.

## Model and evidence snapshot

- Held-out chronological test: 7,443 records; accuracy 0.952, precision 0.528, recall 0.554, F1 0.541, ROC AUC 0.959, average precision 0.601.
- Validation-selected threshold: 0.2983. Scores are uncalibrated and not probabilities.
- Test confusion matrix: 6,879 true negatives, 187 false positives, 168 false negatives, 209 true positives.
- Three measured EDA findings and real permutation-SHAP global/local explanations are in `reports/generated/`.
- The sample is deterministic and not citywide-representative; the target is a research benchmark, not an official SLA.

## Remaining work and blockers

- **Remaining:** Review the staged diff, commit, and push if GitHub permissions permit.
- **Blocked:** None.
- **Known limitations:** See `KNOWN_ISSUES.md`; no hosted deployment, paid LLM, or official resolution SLA is claimed.
- **User action required:** None for local completion. Any GitHub permission failure will be reported without attempting to bypass it.

## Release state

- **Tests:** 11 passed; Ruff passed; all 11 Streamlit routes passed AppTest; temporary HTTP health check returned 200.
- **Git:** Existing `main` branch and `origin` remote; implementation is not yet committed.
- **Last successful checkpoint:** Final test/lint/UI check, PDF privacy/page validation, ZIP integrity/exclusions, and HTTP health verification.
- **Current risk:** Medium until the public-safe remote push is confirmed.
- **Next exact actions:** Review staged public changes for scope and sensitive content, commit with the required co-author trailer, then push normally and confirm the remote result.
