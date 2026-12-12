# CivicSense AI Visual QA Report

## Release status

Automated application and artifact checks passed for the grouped navigation redesign and optional 3D terrain. A live browser canvas was also inspected at an 819px viewport width. This is a limited narrow-layout check, not a full desktop/tablet/mobile or accessibility audit.

## Verified

- Pytest: 20 passed, 0 failures.
- Ruff: passed.
- All 12 Streamlit routes started and ran through AppTest.
- AppTest clicked the grouped sidebar navigation button and confirmed the selected page.
- The default 3D terrain route rendered from the current real sample; the alternate rounded point-map selector also ran without errors.
- The 3D aggregation produced 1,851 supported rounded area/year cells from 42,707 resolved records, covering 2020–2024 and all five boroughs.
- Browser inspection confirmed the grouped active navigation, readable two-column KPI cards at 819px, and the 3D scene with year playback controls. The first render showed cramped KPI cards and a compressed 3D aspect ratio; both were adjusted and rechecked.
- Reports Center date filtering/download controls and a grounded assistant query passed the delivery interaction checks.
- Guide PDF generation and ZIP integrity/privacy-exclusion checks passed.
- CSS includes visible focus treatments and `prefers-reduced-motion` handling; focus and reduced-motion behavior have not been independently tested.

## Not visually verified in this release

- Standard desktop/laptop screenshots and mobile-width visual inspection.
- Keyboard-only traversal and screen-reader announcements.
- Formal WCAG contrast/accessibility conformance.
- Plotly animation playback controls and WebGL behavior across supported browsers.
- PyDeck rendering/fallback behavior in a real browser.
- Small-screen table/sidebar usability and page height.

Prior mobile/headless captures were inconsistent. The 819px browser preview establishes that the recent KPI and 3D layout refinements render in one browser viewport; it does not establish full responsive behavior. AppTest is not a substitute for comprehensive browser QA.

## Release acceptance boundary

- Navigation exposes all pages through native buttons and preserves an explicit active state.
- No unsupported live status, calibrated probability, causal claim, or official SLA determination is represented.
- The 3D view is an animated, aggregated visualization of historical resolved sample records; coordinates are coarsely rounded and low-support cells are omitted.
- Manual responsive/accessibility/browser-rendering QA remains open.
