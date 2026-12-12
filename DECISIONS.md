# Architecture and Methodology Decisions

## D-001 — Use the official NYC Open Data Socrata API
- **Decision:** Acquire selected fields from dataset `erm2-nwe9` through its public API in bounded date windows.
- **Reason:** The dataset is real, official, and the required source; the full dataset is very large.
- **Alternatives considered:** Full export; third-party mirrors. Rejected because full export is wasteful and mirrors weaken provenance.
- **Consequences:** Local sample retrieval is reproducible and capped; a sample is not the complete city dataset.
- **Date:** 2026-12-12.

## D-002 — Treat 30 days as a research resolution-time benchmark
- **Decision:** Label valid, resolved requests as breaches only when close time is more than 30 calendar days after creation.
- **Reason:** The source metadata describes `due_date` as an expected agency update deadline, not necessarily the resolution deadline. Using it as a resolution SLA would overstate what the source says.
- **Alternatives considered:** Claim `due_date` is a resolution SLA; use a different unvalidated category-specific SLA. Rejected pending authoritative resolution-time goals.
- **Consequences:** Outputs are benchmark risk scores, not official SLA compliance judgments. Threshold sensitivity should be discussed.
- **Date:** 2026-12-12.

## D-003 — Exclude unresolved requests from supervised outcome labels
- **Decision:** Train only on closed requests with valid creation/closure timestamps; do not label still-open cases as non-breaches.
- **Reason:** Their final resolution time is right-censored and unknown.
- **Alternatives considered:** Label open cases as negative; infer closure outcomes. Rejected as outcome leakage/mislabeling.
- **Consequences:** Training population represents historical resolved records and may differ from currently open cases.
- **Date:** 2026-12-12.

## D-004 — Prediction time is request creation
- **Decision:** Use intake-time features only; exclude closure, status, due date, resolution text/date, IDs, and post-intake updates.
- **Reason:** Prevent target leakage and align with the user's stated prediction moment.
- **Alternatives considered:** Use every available source column. Rejected because many columns are created after intake or encode the outcome.
- **Consequences:** Some potentially predictive fields are intentionally unavailable to the model.
- **Date:** 2026-12-12.

## D-005 — Keep identical timestamps together in chronological partitions
- **Decision:** Partition by complete creation-timestamp groups and construct temporal cross-validation folds from unique timestamps.
- **Reason:** Row-position splits can place simultaneous requests on both sides of a boundary, undermining strict temporal separation.
- **Alternatives considered:** Keep row-based slicing; split on date strings without checking exact timestamps. Rejected because both can split tied timestamps.
- **Consequences:** Partitions are approximately 70/15/15 by row count, with tiny deviations allowed to preserve timestamps; the held-out test contains 7,443 records.
- **Date:** 2026-12-12.

## D-006 — Keep the AI assistant local and deterministic
- **Decision:** Use explicit supported local data calculations and saved-model tools instead of a hosted LLM or multi-agent orchestration.
- **Reason:** The core application must work without paid APIs or secrets, and numerical responses should be grounded in actual loaded data.
- **Alternatives considered:** Optional hosted provider integration and RAG. Deferred because no API authorization or source index is available.
- **Consequences:** The assistant handles a bounded set of questions and clearly does not claim generative reasoning.
- **Date:** 2026-12-12.

## D-007 — Export filtered reports as aggregates only
- **Decision:** The Reports Center exports filtered summary and group-level counts/rates in PDF and CSV; it does not export request-level identifiers, addresses, or coordinates.
- **Reason:** The report is for portfolio-level operational review and should minimize exposure of case-level data.
- **Alternatives considered:** Reuse the complaint explorer's case-level export; rejected because it expands disclosure without adding value to the requested report summary.
- **Consequences:** Reports can be audited against their date/borough/category filters, but users needing individual case details must use the separate source-data views in the local-only application.
- **Date:** 2026-12-12.

## D-008 — Keep the enhanced analytics assistant local and evidence-bound
- **Decision:** Route supported natural-language questions to explicit local calculations and expose group evidence; use the trained model only for requested open-case rankings.
- **Reason:** The interface should feel useful and conversational without introducing unsupported answers, external data transfer, paid-service dependencies, or uncalibrated probability claims.
- **Alternatives considered:** Hosted generative model, RAG, and autonomous tool use; deferred because no provider authorization, privacy design, or retrieval corpus is configured.
- **Consequences:** The assistant answers a bounded set of questions and tells users when an input is unsupported. It is not a general-purpose LLM.
- **Date:** 2026-12-12.

## D-009 — Consolidate public-facing manuals into one maintained guide
- **Decision:** Maintain one complete Markdown project guide and generate one PDF from it; remove the separate public manuals and submission PDFs.
- **Reason:** The project needed one authoritative setup, operations, architecture, data, AI, and responsible-use reference rather than overlapping documents.
- **Alternatives considered:** Keep multiple PDFs and wiki-style docs; rejected to reduce duplication and conflicting run instructions.
- **Consequences:** `docs/CivicSense_AI_Complete_Guide.md` is the source of truth for user-facing documentation; the release builder generates its matching PDF. Project-control files at the repository root remain for active task/status tracking, and private academic team material remains in the local-only submission archive.
- **Date:** 2026-12-12.
