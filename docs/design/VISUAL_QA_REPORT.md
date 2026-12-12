# CivicSense AI Visual QA Report

## Release status

Automated application and artifact checks passed for the grouped navigation redesign and optional 3D terrain. No new browser screenshot was captured for this release; visual layout and browser-specific rendering are not claimed as manually verified.

## Verified

- Pytest: 20 passed, 0 failures.
- Ruff: passed.
- All 12 Streamlit routes started and ran through AppTest.
- AppTest clicked the grouped sidebar navigation button and confirmed the selected page.
- The default 3D terrain route rendered from the current real sample; the alternate rounded point-map selector also ran without errors.
- The 3D aggregation produced 1,851 supported rounded area/year cells from 42,707 resolved records, covering 2020–2024 and all five boroughs.
- Reports Center date filtering/download controls and a grounded assistant query passed the delivery interaction checks.
- Guide PDF generation and ZIP integrity/privacy-exclusion checks passed.
- CSS includes visible focus treatments and `prefers-reduced-motion` handling; these rules have not been independently measured in a browser.

## Not visually verified in this release

- Desktop, laptop, tablet, and mobile screenshots.
- Keyboard-only traversal and screen-reader announcements.
- Formal WCAG contrast/accessibility conformance.
- Plotly animation playback and WebGL behavior in supported browsers.
- PyDeck rendering/fallback behavior in a real browser.
- Small-screen table/sidebar usability and page height.

The prior desktop screenshot showed a coherent dark shell, but prior mobile/headless captures were inconsistent. This report does not treat AppTest as a substitute for browser QA.

## Release acceptance boundary

- Navigation exposes all pages through native buttons and preserves an explicit active state.
- No unsupported live status, calibrated probability, causal claim, or official SLA determination is represented.
- The 3D view is an animated, aggregated visualization of historical resolved sample records; coordinates are coarsely rounded and low-support cells are omitted.
- Manual responsive/accessibility/browser-rendering QA remains open.
