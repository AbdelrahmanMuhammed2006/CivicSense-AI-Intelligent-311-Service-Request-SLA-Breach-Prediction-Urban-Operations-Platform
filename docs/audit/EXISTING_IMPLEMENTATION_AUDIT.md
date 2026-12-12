# Existing Implementation Audit

**Audit date:** 2026-12-12 (initial baseline; follow-up status below)

## Verification basis

- This table records the initial implementation audit baseline; the current follow-up findings are documented in the refreshed feature classifications and `docs/design/VISUAL_QA_REPORT.md`.
- Repository branch inspected: `main`
- Live Streamlit health: HTTP 200 at `http://127.0.0.1:8501`
- Streamlit startup through AppTest: no exceptions
- All 12 configured pages: no AppTest exceptions
- Pytest: 18 tests passing
- Ruff: clean
- Saved model artifact: loads successfully
- Live data/model check: 53,000 sample rows; HGB pipeline artifact loaded
- Follow-up UI change: grouped button navigation and optional animated 3D terrain added; current release checks are recorded in `PROJECT_STATUS.md` and the generated delivery check report.

## Feature classifications

| Area | Classification | Evidence | Problems | Priority |
|---|---|---|---|---|
| Official NYC data acquisition | Implemented but needs improvement | `src/civicsense/ingest.py`, `data/raw/` and manifest | Sample is capped/non-random; exact refresh cadence and API outage fallback are not productized | P1 |
| Cleaning and right-censoring | Fully implemented and verified | `src/civicsense/data.py`, data tests | Negative-duration/invalidation quality is complete; open and invalid outcomes are reported separately in the reporting module | P0 |
| Intake-time feature contract | Fully implemented and verified | `make_features`, forbidden-feature set, tests | Feature set is defensible; a few inferred real-world feature reliability issues remain | P0 |
| Chronological splitting | Fully implemented and verified | `chronological_partitions`, timestamp-aware CV tests | Partitions require both classes in each outer split and can fail on a sufficiently small redraw | P1 |
| Baseline and three models | Fully implemented and verified | `src/civicsense/train.py` | Comparison, candidate selection, and final test are present; tuning is limited to logistic regression | P1 |
| Calibration | Diagnostics implemented; calibration not deployed | Brier/ECE/reliability bins and `calibrated=false` metadata | Raw scores are not probabilities; subgroup uncertainty remains limited | P1 |
| Classification metrics | Fully implemented and verified | Model metrics JSON and evaluation page | Metrics are real; threshold tradeoffs remain sample/test-period specific | P1 |
| EDA breadth | Implemented | `scripts/run_eda.py`, named univariate/bivariate/multivariate summaries and measured findings | Findings remain descriptive and sample-dependent | P1 |
| Local SHAP | Fully implemented and verified | `src/civicsense/explainability.py`, app actions | Permutation SHAP is real but compute can be slow and has no cached progress state | P1 |
| Saved pipeline reload | Fully implemented and verified | Pipeline joblib, reload test | Model metadata contains a recent retraining timestamp and must be kept synchronized | P0 |
| Batch prediction | Implemented but needs improvement | `src/civicsense/batch.py`, app page | Upload validation exists; there is no detailed row-by-row error export or real processing progress | P1 |
| Reports center | Fully implemented and verified | Reporting module/tests/AppTest | Good privacy boundary; actual browser download behavior not inspected through a screenshot tool | P1 |
| Grounded local assistant | Implemented but needs improvement | `src/civicsense/assistant.py`, app chat | Useful bounded natural-language analytics exist; no tool registry, source citations, or safe external LLM workflow | P1 |
| Geospatial intelligence | Implemented for sample exploration | PyDeck rounded point map and aggregated Plotly 3D closure-time terrain; `build_urban_terrain` tests | No borough boundary layer, live feed, or production hotspot/risk overlay | P1 |
| Premium visual system | Implemented; browser QA incomplete | Shared dark-first UI, status strip, themed Plotly, animated page intro, focus/reduced-motion CSS | Responsive, visual, and browser/WebGL behavior remain unverified in a reliable live browser | P1 |
| Navigation and IA | Implemented | Grouped numbered sidebar buttons, active primary state, 12 routes | Screen-reader and small-screen navigation require manual audit | P1 |
| Responsive behavior | Partially implemented | Streamlit columns and CSS | Not browser-tested across widths; tables and sidebar need explicit verification | P1 |
| Accessibility | Partially implemented | Native controls and labels | Contrast, focus, reduced-motion, keyboard flow, and screen-reader semantics require audit | P1 |
| Data freshness/system health | Partially implemented | Sidebar/model loaded state | No authoritative data timestamp, model version, source health, or last operation panel | P1 |
| Agentic AI/provider integration | Missing | No LLM/provider dependency or tool registry | External agentic behavior must remain deferred until provider/security design is authorized | P2 |

## Major correctness findings

1. The application starts and every route passes AppTest; the follow-up build additionally exercises the navigation button and default 3D map route.
2. The model pipeline and reload contract are real.
3. The target and feature contract are defensible and no obvious target leakage is present in the core model matrix.
4. Raw model scores are correctly labeled uncalibrated.
5. The real-data model status, test metrics, and HGB selection should remain sourced from generated JSON rather than hard-coded prose.
6. EDA has named univariate, bivariate, and multivariate summaries; findings are descriptive and sample-dependent.
7. The assistant is deterministic and real; it is not an LLM or autonomous agent.
8. The map includes a rounded point view and a supported-cell 3D descriptive view; it is not a live operational map.
9. The UI has a dark-first shell and grouped button navigation. Browser-level responsive and accessibility QA remains open.
10. Academic and product boundaries remain explicit: local prototype, no hosted LLM/RAG, no calibrated probability, and no official SLA.

## Remaining work (not a release blocker)

- Perform reliable desktop/tablet/mobile browser and keyboard/screen-reader review, including Plotly 3D/WebGL and PyDeck fallback.
- Consider supported subgroup uncertainty and richer model-threshold exploration only with defensible real-data analysis.
- Keep any future data freshness indicator tied to a verifiable source manifest/model artifact; do not imply live service health.
- Hosting, authentication, RAG, and generative agent workflows remain deferred and are not academic completion blockers for the local prototype.
