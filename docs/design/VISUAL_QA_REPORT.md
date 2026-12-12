# CivicSense AI Visual QA Report

## Status

Initial visual QA was completed through a live Chrome screenshot at 1440x1000, plus AppTest and live health checks. A later headless screenshot pass became unreliable after repeated Streamlit server restart cycles, so remaining screenshot claims are limited to the inspected desktop frame and no unverified claims are made for pages not inspected.

## Runtime verification completed

- Streamlit server launched on `127.0.0.1:8501` and HTTP health was verified
- Health endpoint returned HTTP 200
- AppTest startup completed without exceptions
- All 12 configured pages passed AppTest navigation
- AppTest route smoke check remained independent of browser CSS rendering
- Desktop Chrome screenshot inspected at 1440x1000
- The desktop frame showed a coherent dark shell, readable status/KPI hierarchy, branded sidebar, and real charts
- A 390px mobile capture was attempted; the browser showed the collapsed/expanded sidebar risk, so final responsive QA requires an interactive browser session
- A later clean-server headless capture was unreliable/blank; no visual pass is claimed from that output

## Pending visual verification

- Desktop screenshot at 1440x900
- Laptop screenshot at 1366x768
- Tablet responsive check
- Mobile-width responsive check (headless attempt incomplete)
- Chart readability and sidebar height
- Form focus/keyboard state
- Reduced-motion rendering
- PyDeck fallback and browser WebGL behavior

## Required QA exit criteria

- Distinct visual identity visible in screenshots
- Page hierarchy remains readable at 1366x768
- Sidebar/navigation can reach every page
- Tables do not become unusable on smaller widths
- Charts remain legible and use semantic colors
- AI chat and evidence tables preserve clear hierarchy
- No unsupported external or live status is represented
