# CivicSense AI Transformation Plan

## Product objective

Transform the existing Streamlit prototype into a coherent urban-intelligence command platform without weakening the 30-day research benchmark, chronological methodology, right-censoring treatment, or uncalibrated-score caveats.

## P0 workstreams

1. **Core correctness**
   - Verify model artifact/metadata consistency.
   - Synchronize public metrics and status.
   - Preserve anti-leakage and right-censoring behavior.
   - Acceptance: tests pass; AppTest routes pass; artifact loads; no stale metric claim.

2. **Runtime reliability**
   - Verify app startup and health.
   - Remove old route/navigation assumptions.
   - Acceptance: HTTP health responds; every page is navigable; no AppTest exceptions.

3. **Security/privacy**
   - No raw data/secrets/private IDs in public Git or public guide.
   - Exports remain aggregate or explicitly privacy-limited.
   - Acceptance: privacy scan and ZIP exclusions pass.

## P1 workstreams

1. **Visual identity and shell**
   - Midnight navy command-center theme, cyan/teal system, stable semantic colors.
   - Persistent branded shell and grouped navigation.
   - Acceptance: coherent 12-page navigation, readable contrast, no default-white-product feel.

2. **Page redesign**
   - Command center: real KPIs, risk distribution, trends, category/borough intelligence.
   - Explorer and operations: actual filters, ranked queues, case context.
   - Observatory and explainability: real metrics, curves, confusion matrix, SHAP.
   - Acceptance: all core interactions remain real and every chart answers a defined question.

3. **Data/ML expansion**
   - Explicit univariate, bivariate, and multivariate EDA.
   - Calibration assessment.
   - Threshold and subgroup exploration.
   - Acceptance: generated evidence and tests distinguish core metrics from optional diagnostics.

4. **AI assistant**
   - Expand grounded tools and evidence structure.
   - Add clear tool/source state and safe fallback behavior.
   - Acceptance: no fabricated statistics or external provider claim.

5. **Geospatial intelligence**
   - Dark map style, borough/category filters, case selection, and aggregate hotspot overlays.
   - Acceptance: every map point derives from sample coordinates and privacy rounding remains enforced.

## P2 workstreams

- Saved views and persistent case notes require authentication/database; no fake implementation.
- Hosted LLM/RAG/agents require provider, security, and cost approval.
- 3D city treatment requires a static fallback and performance/accessible verification.

## Execution sequence

1. Record this audit and synchronize status.
2. Establish reusable dark-first CSS/components.
3. Redesign command center and common shell.
4. Improve observatory, assistant, map, and batch/explorer experiences.
5. Add new tests and Visual QA evidence.
6. Run builder; inspect ZIP/privacy/diff; commit and push.
