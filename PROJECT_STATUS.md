# Project Status

**Objective:** Deliver CivicSense AI, a reproducible NYC 311 service-request resolution-risk research prototype aligned with Idea 03.

**Current phase:** Complete — final public-safe release published
**Current milestone:** AI/command-center checkpoint and final academic/mobile package are on `origin/main`
**Current task:** No remaining implementation or release task

## Completed work

- Reviewed the available academic requirements/Idea 03 material and existing audit evidence. The 30-day target is explicitly a research benchmark, not an official NYC SLA.
- Acquired the real NYC Open Data sample. It has 53,000 rows: 49,623 resolved outcomes and 3,377 open/right-censored records excluded from supervised labels.
- Preserved the saved nine-feature creation-time pipeline; no retraining or artifact replacement was needed for the v2 functionality.
- Implemented score/calibration semantics, training-support OOD flags, numeric PSI/categorical TVD monitoring, deterministic triage-query parsing, and a counterfactual guardrail that refuses unsupported action-effect claims.
- Reorganized the Streamlit app into ten command-center workspaces and 16 content routes. AppTest covers navigation, route startup, reporting controls, map modes, and assistant interaction.
- Generated and executed the eight-section real-data Jupyter notebook. All eight code cells executed; nbformat validation passed with no error outputs.
- Created the project/provenance overview, file-by-file architecture encyclopedia, formal public-redacted academic report, data dictionary/leakage firewall, model card, 45-question viva guide, five-minute demo and role matrix, and cleanup audit log.
- Created the standalone offline mobile companion with 11 anonymized real open-case model-score examples, a review-threshold control, strict 30-day benchmark exercise, 45-question study flow, rubric, and architecture explorer.
- Added Windows/POSIX launchers and Make targets. The Windows launcher served a healthy Streamlit app; POSIX shell syntax and Make dry-run checks passed.
- Generated the public HTML/PDF academic report and guide PDF, plus the private local report. The 80-member delivery ZIP passed CRC and roster name/ID privacy scans; raw/private data is excluded.

## Verification snapshot

- Full suite: **26 pytest tests passed**.
- Ruff: passed for the repository, including the generated notebook.
- Streamlit AppTest: all **10 workspaces / 16 routes** passed, including map, reports, and grounded-assistant interactions.
- Notebook: 18 cells; all 8 code cells executed without errors.
- Mobile companion: Node syntax check and browser checks for the queue, threshold/review behavior, and viva search passed; it has no external runtime dependencies.
- Dependency consistency: `pip check` found no broken requirements.
- Generated outputs: public guide PDF 11 pages, public academic report PDF 4 pages, local private report PDF 7 pages.
- GitHub: phase 1 `c8d0fb9` and final package `372cc962511abf34ab0a8bb26316d540643cccfb` were pushed; remote `main` matched the local final package commit.

## In progress

- None.

## Remaining work

- No remaining work for the requested deliverable. Optional physical-device/accessibility review and independent operational validation are recorded as future limitations, not blockers.

## Blocked work and user action

- **Blocked:** None.
- **User action required:** None for the local/public-safe release. Any future operational use would require authoritative SLA definitions, independent validation, and deployment governance.

## Known issues and risk

- **Risk level:** Medium for any real-world operational use.
- Scores are uncalibrated; the target is not an official SLA; sample representativeness and future-period performance are unestablished.
- SHAP and group metrics are associational/descriptive. No intervention data supports action counterfactuals.
- Physical mobile-device, formal accessibility, and production/security reviews are not complete. See `KNOWN_ISSUES.md`.

## Git and checkpoint state

- **Branch:** `main`.
- **Final release checkpoint:** `372cc962511abf34ab0a8bb26316d540643cccfb`, confirmed on `origin/main`.
- **Previous checkpoint:** `c8d0fb953403b044f2f3a121789625300566984b`, the AI governance and command-center milestone.
- **Git status:** The release was verified clean after checkpoint #2; the final project-state note and refreshed archive are the only closeout changes.
- Private roster materials and raw data are excluded from public artifacts and the archive.

## Last successful checkpoint

`372cc962511abf34ab0a8bb26316d540643cccfb` on `origin/main`.
