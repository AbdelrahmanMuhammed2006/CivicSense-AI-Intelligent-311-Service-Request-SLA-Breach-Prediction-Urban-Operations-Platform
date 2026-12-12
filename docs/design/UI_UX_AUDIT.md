# CivicSense AI UI/UX Audit

## Initial state

The app was functional but stylistically light, widget-heavy, and primarily composed of Streamlit defaults and repeated metrics/tables. Navigation was a flat radio list. The executive dashboard had real evidence but lacked a command-center hierarchy.

## Verified issues

- No cohesive dark-first product shell.
- Flat 12-item sidebar without navigation groups or page descriptors.
- Header/caption/warning hierarchy is repetitive across every page.
- KPI cards are default and repeated rather than designed as a semantic signal system.
- Tables are functional but have limited risk/status emphasis.
- AI assistant is useful but not visually first-class.
- Charts use mostly default Plotly styling.
- Map is a native Streamlit map, not an urban-intelligence geospatial view.
- System/model/data freshness status is not prominent.
- Mobile/tablet behavior is not visually verified.
- Loading, focus, and reduced-motion behavior need explicit CSS/markup.

## Required fixes

- Add a branded header and page-intro system.
- Add grouped navigation and active-page context.
- Add dark theme tokens and semantic chart templates.
- Redesign command center with 5-6 meaningful panels.
- Add status and model health strip using real artifacts.
- Add reusable CSS and component helper module.
- Improve Plotly titles, axes, tooltips, and semantic colors.
- Add a dark PyDeck map with borough/category filters and source privacy controls.
- Improve assistant message hierarchy and sources/tool state.
- Add browser screenshot QA once a visual browser is available.
