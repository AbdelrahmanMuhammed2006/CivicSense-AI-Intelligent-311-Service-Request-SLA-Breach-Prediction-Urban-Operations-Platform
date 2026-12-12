# Handoff

**Project:** CivicSense AI, Idea 03 — NYC 311 service-request resolution-risk research prototype.

**Working state:** The local Streamlit app has grouped, numbered button navigation (no radio circles), refined gradient/focus/hover treatments, reduced-motion-aware page transitions, and a selectable 3D closure-time terrain alongside the rounded PyDeck point map. Academic ML/model behavior was not changed.

**Verified:** Full release builder passed 20 tests, Ruff, all 12 AppTest routes, a sidebar navigation click, the 3D route and point-map switch, Reports Center filtering/download controls, and a grounded assistant query. The 11-page public guide PDF and 54-file local ZIP were regenerated; ZIP integrity and exclusions passed. The terrain aggregates 42,707 resolved records into 1,851 supported rounded area/year cells across all five boroughs and 2020–2024. A live 819px browser preview verified grouped navigation, wrapped KPIs, and the 3D scene; standard desktop/mobile, formal accessibility, screen-reader, and browser-specific WebGL/PyDeck verification remain open.

**Important files:** `app.py`, `src/civicsense/ui.py`, `tests/test_ui.py`, `scripts/build_delivery.py`, `docs/CivicSense_AI_Complete_Guide.md`, `docs/audit/ACADEMIC_REQUIREMENTS_GAP_ANALYSIS.md`, `docs/design/VISUAL_QA_REPORT.md`, and project control files.

**Current deliverables:** Public user guide Markdown/PDF in `docs/`; local `CivicSense_AI_Final_Delivery.zip`; raw sample, private report, and team details are not public Git content. The ZIP is a local handoff package and is not committed.

**Current blocker:** None.

**Latest stable checkpoint:** `e717b6596299fc0d2a6caf9bf423c8f675408821` is on `origin/main`. It includes the grouped UI, responsive KPI refinement, and animated 3D terrain.

**Next exact actions:** None for implementation. Optional manual browser/accessibility verification remains documented; do not repeat the already-passing automated release build unless code changes.

**Do not repeat:** Do not download the full NYC dataset; do not label unresolved requests negative; do not use `due_date` as the resolution SLA; do not commit raw/private files or the ZIP; do not claim calibration, citywide representativeness, official SLA status, hosted deployment, or generative AI.
