# Existing Implementation Audit

**Audit date:** 2026-12-12

## Verification basis

- Repository branch inspected: `main`
- Live Streamlit health: HTTP 200 at `http://127.0.0.1:8501`
- Streamlit startup through AppTest: no exceptions
- All 12 configured pages: no AppTest exceptions
- Pytest: 18 tests passing
- Ruff: clean
- Saved model artifact: loads successfully
- Live data/model check: 53,000 sample rows; HGB pipeline artifact loaded

## Feature classifications

| Area | Classification | Evidence | Problems | Priority |
|---|---|---|---|---|
| Official NYC data acquisition | Implemented but needs improvement | `src/civicsense/ingest.py`, `data/raw/` and manifest | Sample is capped/non-random; exact refresh cadence and API outage fallback are not productized | P1 |
| Cleaning and right-censoring | Fully implemented and verified | `src/civicsense/data.py`, data tests | Negative-duration/invalidation quality is complete; open and invalid outcomes are reported separately in the reporting module | P0 |
| Intake-time feature contract | Fully implemented and verified | `make_features`, forbidden-feature set, tests | Feature set is defensible; a few inferred real-world feature reliability issues remain | P0 |
| Chronological splitting | Fully implemented and verified | `chronological_partitions`, timestamp-aware CV tests | Partitions require both classes in each outer split and can fail on a sufficiently small redraw | P1 |
| Baseline and three models | Fully implemented and verified | `src/civicsense/train.py` | Comparison, candidate selection, and final test are present; tuning is limited to logistic regression | P1 |
| Calibration | Missing | Metadata explicitly reports `calibrated=false` | Raw scores are not probabilities; no calibration curve or Brier score | P1 |
| Classification metrics | Fully implemented and verified | Model metrics JSON and evaluation page | Metrics are real; page lacks calibration and richer error visualizations | P1 |
| EDA breadth | Implemented but needs improvement | `scripts/run_eda.py`, 3 findings | Univariate/bivariate/multivariate coverage is less explicit than the academic requirement | P1 |
| Local SHAP | Fully implemented and verified | `src/civicsense/explainability.py`, app actions | Permutation SHAP is real but compute can be slow and has no cached progress state | P1 |
| Saved pipeline reload | Fully implemented and verified | Pipeline joblib, reload test | Model metadata contains a recent retraining timestamp and must be kept synchronized | P0 |
| Batch prediction | Implemented but needs improvement | `src/civicsense/batch.py`, app page | Upload validation exists; there is no detailed row-by-row error export or real processing progress | P1 |
| Reports center | Fully implemented and verified | Reporting module/tests/AppTest | Good privacy boundary; actual browser download behavior not inspected through a screenshot tool | P1 |
| Grounded local assistant | Implemented but needs improvement | `src/civicsense/assistant.py`, app chat | Useful bounded natural-language analytics exist; no tool registry, source citations, or safe external LLM workflow | P1 |
| Geospatial intelligence | Partially implemented | Native Streamlit map and rounded coordinates | No borough boundaries, hotspots, category overlays, map controls, or risk overlay | P1 |
| Premium visual system | Implemented but needs interactive verification | Shared dark-first `civicsense.ui` system, status strip, themed Plotly charts, PyDeck map | Desktop inspection is coherent; interactive mobile and browser-wide visual QA remain incomplete | P1 |
| Navigation and IA | Implemented but needs improvement | Sidebar radio, 12 pages | Navigation works but is text-only and lacks grouping, page metadata, and context | P1 |
| Responsive behavior | Partially implemented | Streamlit columns and CSS | Not browser-tested across widths; tables and sidebar need explicit verification | P1 |
| Accessibility | Partially implemented | Native controls and labels | Contrast, focus, reduced-motion, keyboard flow, and screen-reader semantics require audit | P1 |
| Data freshness/system health | Partially implemented | Sidebar/model loaded state | No authoritative data timestamp, model version, source health, or last operation panel | P1 |
| Agentic AI/provider integration | Missing | No LLM/provider dependency or tool registry | External agentic behavior must remain deferred until provider/security design is authorized | P2 |

## Major correctness findings

1. The application starts and every route passes AppTest.
2. The model pipeline and reload contract are real.
3. The target and feature contract are defensible and no obvious target leakage is present in the core model matrix.
4. Raw model scores are correctly labeled uncalibrated.
5. The real-data model status, test metrics, and HGB selection should remain sourced from generated JSON rather than hard-coded prose.
6. EDA contains evidence-based complaint, borough, and weekday findings but not a clearly named multivariate section.
7. The assistant is deterministic and real; it is not an LLM or autonomous agent.
8. The map, while functional, is a native point map without advanced overlays.
9. The UI is branded partially but does not yet have a complete dark-first command-platform shell.
10. Status and task records include older verification counts and need synchronization as the product changes.

## P0 work before optional expansion

- Verify and, if needed, fix model artifact/metadata synchronization.
- Keep all public metrics sourced from generated files.
- Remove stale public documentation claims.
- Add robust tests for assistant entity matching and reporting filters.
- Add a working dark-first shell with no changes to the prediction contract.

## P1 work

- Add named univariate/bivariate/multivariate EDA evidence.
- Add calibration metrics and a calibration view.
- Add richer model comparison/threshold exploration.
- Add real geospatial filtering and risk overlays.
- Improve navigation grouping and responsive tables.
- Add page-level loading/empty/error states.
- Improve batch row validation feedback.
