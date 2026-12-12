# Known Issues and Limitations

## Confirmed methodological limitations

- The 53,000-row sample selects latest creation timestamps per quarter and adds a recent open-case slice. It is deterministic, non-random, and cannot establish citywide representativeness.
- `due_date` is described by official dataset metadata as an expected update date based on internal SLAs. It must not be presented as a resolution deadline without separate authoritative evidence.
- 3,377 open requests (6.37% of the sample) have unknown final outcomes and are excluded from supervised training. Historical resolved cases may differ from currently open cases.
- A fixed 30-calendar-day research benchmark is not an official NYC SLA and does not model business hours, holidays, or category-specific service goals.
- The latest held-out chronological test yielded average precision 0.601, precision 0.528, recall 0.554, and F1 0.541 at a validation-selected threshold. Scores are uncalibrated; false positives/negatives remain consequential.
- Historical correlations and SHAP explanations are not causal findings and do not establish agency performance.
- The data publisher metadata did not expose a license ID or rights statement. Review the current NYC Open Data terms before redistributing source-derived material.

## Product limitations

- The application and deterministic analytics assistant are local-only. There is no hosted deployment, authentication, database, paid LLM, RAG, or multi-agent workflow.
- Risk scores are not calibrated probabilities; the 30-day target is a research benchmark, not an official resolution SLA.
- The analytics assistant supports a bounded set of local natural-language question patterns; it is not a general-purpose generative LLM. AppTest checks the benchmark comparison workflow but does not replace evaluation with real users.
- AppTest verifies startup/navigation across all 12 pages and exercises the Reports Center date filter/download-control presence and assistant answer interaction. It does not replace real browser download testing, accessibility, load, or security testing.
- The new 3D closure-time terrain aggregates the current bounded sample into coarse spatial cells and omits cells with fewer than eight resolved records per borough/year cell. It is descriptive, not live, causal, or a city operations risk overlay.
- The new grouped navigation and motion styles pass AppTest, but mobile layout, browser keyboard/screen-reader behavior, formal WCAG conformance, Plotly WebGL, and PyDeck fallback still need real-browser verification.
- Prediction telemetry deliberately does not call raw score entropy calibrated uncertainty; the saved model remains uncalibrated and no calibration map has been fitted.
- PSI/TVD and OOD support flags compare against a frozen training-only reference; they do not prove model decay, population harm, or that retraining is appropriate.
- The counterfactual helper cannot recommend real operational actions because intervention/treatment fields are absent. It returns an explicit governance notice.
- The standalone mobile companion embeds a small anonymized snapshot of real open-case scores from the saved model; it is not a live City feed, does not re-run the Python estimator, and does not score arbitrary user-created cases.
- Browser preview and AppTest do not substitute for testing on physical iOS Safari/Android Chrome devices, a screen reader, or a formal accessibility audit.
- University/faculty, course/section, instructor, supervisor, and TA metadata were not located in the accessible project sources; public academic artifacts intentionally state this limitation rather than fabricate values.
