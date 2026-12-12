# CivicSense AI — File-by-File Codebase Encyclopedia

This is an architectural guide to maintained project files, not a line-by-line commentary. Generated caches, the local virtual environment, raw/intermediate datasets, private roster files, and temporary server logs are excluded from the public codebase. Runtime reports and the locally generated delivery ZIP are described separately because they are generated outputs.

## Repository root and runtime configuration

| File | Purpose, inputs, and outputs |
|---|---|
| `README.md` | Entry point for the project. Explains the use case, setup, data/model workflow, app launch, and scientific limitations; points readers to the detailed project guide. |
| `app.py` | Streamlit application entry point. Loads the local NYC sample and saved pipeline, routes ten primary workspaces to the existing analytical screens, applies global threshold/borough controls, and renders queues, case analysis, model monitoring, reports, and study materials. |
| `pyproject.toml` | Python package metadata, `src`-layout discovery, Python minimum, and pytest/Ruff configuration. |
| `requirements.txt` | Supported dependency version ranges for data processing, ML, SHAP, Streamlit, reporting, notebook execution, and QA. |
| `.env.example` | Names optional environment configuration without containing credentials; the core application does not require API keys. |
| `.gitignore` | Excludes private submission material, local/raw data, environments, caches, and OS junk while allowing explicitly requested public artifacts. |
| `.gitattributes` | Git text/binary handling conventions that keep line endings and model/report artifacts consistent. |
| `.streamlit/config.toml` | Streamlit theme and server defaults for the dark CivicSense interface. |
| `assets/command_center.css` | Reusable dark glass styling asset for command-center surfaces; `src/civicsense/ui.py` owns Streamlit theme injection and shared UI components. |
| `TASKS.md` | Task IDs, priorities, ownership/workstream, dependencies, acceptance criteria, verification, and current status. |
| `PROJECT_STATUS.md` | Current single source of truth for phase, milestone, test/release evidence, blockers, risks, and next actions. |
| `ROADMAP.md` | Milestone sequence and phase exit criteria. |
| `DECISIONS.md` | Dated data, target, validation, UI, model-governance, privacy, and architecture decisions with alternatives and consequences. |
| `CHANGELOG.md` | Significant user-facing and engineering changes over time. |
| `KNOWN_ISSUES.md` | Explicit methodological, operational, and browser/accessibility limitations. |
| `HANDOFF.md` | Compact recovery note covering project state, evidence, essential files, last stable checkpoint, and actions that must not be repeated. |
| `run_app.bat` | Windows one-command launcher; creates/uses the local environment and starts the Streamlit app without changing the saved model. |
| `run_app.sh` | POSIX shell equivalent for local setup and app launch. |
| `Makefile` | Short cross-platform-friendly task aliases for install, tests, lint, notebook, app, and delivery commands where Make is available. |

## Application and domain package

| File | Purpose, inputs, and outputs |
|---|---|
| `src/civicsense/__init__.py` | Marks the `civicsense` package and provides its public package metadata. |
| `src/civicsense/config.py` | Central feature names, target threshold, forbidden fields, and model/report/data paths used by training, inference, and the UI. |
| `src/civicsense/ingest.py` | Queries the official Socrata API in bounded windows, separately captures recent open cases, and writes the local sample plus provenance manifest. |
| `src/civicsense/data.py` | Parses and validates records, removes invalid/duplicate cases under the data contract, preserves unknown open outcomes, builds the research target, derives creation-time features, and summarizes quality. |
| `src/civicsense/train.py` | Builds the fitted preprocessing/classifier pipeline, performs timestamp-grouped chronological partitions and time-aware CV, selects validation thresholds, evaluates candidates, and serializes the final artifact and metrics. |
| `src/civicsense/predict.py` | Loads the serialized pipeline, validates the nine-feature contract, scores records, computes carefully labeled score telemetry, and creates/checks training-support references for OOD warnings. |
| `src/civicsense/batch.py` | Validates bounded CSV prediction batches, fills allowed unknown categories, calls the shared scoring path, and restricts exported prediction fields. |
| `src/civicsense/explainability.py` | Computes model-aligned permutation-SHAP explanations and global/local reason codes. Its counterfactual interface explicitly refuses to invent operational intervention effects when treatment evidence is absent. |
| `src/civicsense/assistant.py` | Provides deterministic local natural-language filter parsing, grounded aggregate question answering, and human-reviewed triage briefings with association/caveat language. |
| `src/civicsense/drift.py` | Calculates fixed-bin PSI for numeric distributions and TVD for categorical distributions, then reports descriptive shift severity against a training-only reference. |
| `src/civicsense/reporting.py` | Applies validated date/borough/complaint filters and renders aggregate-only CSV/PDF reports without case identifiers or precise addresses. |
| `src/civicsense/ui.py` | Owns workspace-to-route definitions, shared theme/hero/status/KPI/reason-code/copilot components, plot styling, risk badges, and supported rounded spatial aggregation for the 3D terrain. |
| `app.py` | Connects the package APIs to the Streamlit session/navigation, data/model loading, Plotly figures, controls, and user-facing governance notices; it contains no separate training implementation. |

## Training, monitoring, and delivery scripts

| File | Purpose, inputs, and outputs |
|---|---|
| `scripts/run_eda.py` | Generates reproducible descriptive findings and visualizations from the real local sample; writes structured EDA summaries and figures. |
| `scripts/run_shap_report.py` | Runs the saved model against actual sample records and emits global/local SHAP summaries and explanatory figures. |
| `scripts/build_drift_reference.py` | Builds numeric drift bins, category proportions, and support counts from the chronological training partition only; saves JSON references used by the app. |
| `scripts/build_notebook.py` | Creates the eight-section, six-point-rubric notebook from maintained Python pipeline code and can execute it with the configured project kernel. |
| `scripts/build_delivery.py` | Runs tests/lint/AppTest checks, validates evidence artifacts, creates redacted HTML/PDF reports and the local private PDF, then rebuilds and integrity/privacy-checks the sanitized public ZIP. |

## Model and generated evidence

| File or path | Purpose, inputs, and outputs |
|---|---|
| `models/civicsense_pipeline.joblib` | Serialized fitted preprocessing plus `HistGradientBoostingClassifier`; the authoritative source for the trained feature vocabulary and scoring behavior. |
| `models/metadata/model_metadata.json` | Saved model schema, estimator, target/threshold, split, and held-out metric provenance. |
| `models/metadata/drift_reference.json` | Training-partition baseline bins/distributions for PSI and TVD comparisons; contains summary statistics, not raw request rows. |
| `models/metadata/ood_reference_stats.json` | Training-partition category and joint-support counts for informative extrapolation flags. |
| `reports/generated/data_quality.json` | Output of cleaning/quality audit: record, missingness, invalid-date, and censoring summaries. |
| `reports/generated/eda_summary.json` | Structured real-sample EDA metrics used by reports and presentations. |
| `reports/generated/EDA_FINDINGS.md` | Human-readable interpretation of measured EDA findings. |
| `reports/generated/model_metrics.json` | Validation and held-out evaluation metrics, threshold, and comparison data. |
| `reports/generated/shap_summary.json` | Aggregated saved-model SHAP evidence used in reporting. |
| `reports/generated/SHAP_FINDINGS.md` | Human-readable model-attribution findings and interpretation cautions. |
| `reports/generated/pytest_results.xml` | Machine-readable result from the latest delivery-builder test run. |
| `reports/generated/delivery_checks.json` | Latest delivery-builder summary, test/build status, page checks, and archive verification. |
| `reports/generated/pdf_figures/*.png` | Raster figures consumed by academic PDF generation; reproducible from underlying reports and model. |
| `reports/figures/*.html` | Interactive Plotly reports generated by EDA/SHAP scripts for local review. |
| `reports/CivicSense_AI_University_Project_Report.html` | Generated public-redacted academic report; source content is the maintained public report Markdown. |
| `reports/CivicSense_AI_University_Project_Report.pdf` | Paginated public-redacted version generated from the same academic report evidence. |
| `private_submission/CivicSense_AI_Private_Project_Report.pdf` | Local-only report copy with roster details; ignored and excluded from every public archive. |
| `CivicSense_AI_Final_Delivery.zip` | Rebuilt local handoff package of sanitized source and public materials; explicitly not committed or included within itself. |

Generated artifacts are evidence snapshots. Their source data, generation date, and evaluation scope must be preserved when they are refreshed.

## Notebook and academic documentation

| File | Purpose, inputs, and outputs |
|---|---|
| `notebooks/CivicSense_AI_End_to_End_Pipeline.ipynb` | Executed, top-to-bottom walk-through of problem definition, ingestion/schema, quality/censoring, EDA, temporal training, evaluation/calibration diagnostics, SHAP, and governance, using the real local sample. |
| `docs/CivicSense_AI_Complete_Guide.md` | Existing consolidated guide for installation, data, model, app use, testing, and responsible interpretation. |
| `docs/CivicSense_AI_Complete_Guide.pdf` | Generated paginated copy of the complete guide. |
| `docs/PROJECT_OVERVIEW_TECH_STACK_AND_SOURCES.md` | Product concept, source provenance, feature/model contract, technology stack, evidence, architecture, and limitations. |
| `docs/UNIVERSITY_PROJECT_FINAL_REPORT.md` | Public-redacted formal academic report source with research design, implementation, results, ethics, and source references. |
| `docs/FILE_BY_FILE_CODEBASE_ENCYCLOPEDIA.md` | High-level purpose, data flow, and architectural role of maintained files. |
| `docs/DATA_DICTIONARY.md` | Target and input field semantics, exact feature contract, censoring, and excluded leakage fields. |
| `docs/MODEL_CARD.md` | Intended use, evidence, validation, calibration, explainability, monitoring, and prohibited claims. |
| `docs/VIVA_DEFENSE_MASTER_GUIDE.md` | 45 evidence-based defense questions and concise answers for oral examination. |
| `docs/VIVA_LIVE_DEMO_SCRIPT.md` | Five-minute demo timing, presenter role matrix, screens to show, and safe language. |
| `docs/CLEANUP_AND_AUDIT_LOG.md` | Source, privacy, and cleanup decisions, including explicitly verified non-deletions. |
| `docs/audit/ACADEMIC_REQUIREMENTS_GAP_ANALYSIS.md` | Requirement-to-evidence mapping and remaining rubric gaps. |
| `docs/audit/EXISTING_IMPLEMENTATION_AUDIT.md` | Inventory of previously implemented features with code/test/artifact evidence. |
| `docs/audit/TRANSFORMATION_PLAN.md` | Architectural context and scope rationale for the interface transformation. |
| `docs/design/COMPONENT_INVENTORY.md` | Reusable visual components and their owning modules. |
| `docs/design/DESIGN_SYSTEM.md` | Color, typography, spacing, motion, and layout choices for the command interface. |
| `docs/design/UI_UX_AUDIT.md` | Interface usability findings, scope, and remaining design/accessibility risks. |
| `docs/design/VISUAL_QA_REPORT.md` | Recorded browser/UI inspection evidence and explicit limits of the visual review. |

The provided primary requirements and Idea 03 source documents are not duplicated in the public archive. Any private academic roster remains local only. Institution/course/supervisor/TA details are not invented when absent from source material.

## Offline mobile companion

| File | Purpose, inputs, and outputs |
|---|---|
| `mobile_web/index.html` | Self-contained offline mobile study/operations companion with the explicitly labeled benchmark simulator, local sample queue, viva study interaction, six-point rubric, architecture explorer, and non-causal/uncalibrated-score notices. It does not claim to run the Python model offline. |

## Tests

| File | Coverage |
|---|---|
| `tests/test_data.py` | Target boundary, creation-time-only feature contract, invalid/duplicate dates, and prediction timestamp validation. |
| `tests/test_model.py` | Pipeline inference on unseen categories, serialization consistency, chronological partition order, and tied-timestamp grouping. |
| `tests/test_explainability.py` | Alignment of real SHAP values and original feature names. |
| `tests/test_batch.py` | Batch creation timestamp validation, unknown categories, and export-field restrictions. |
| `tests/test_assistant.py` | Grounded aggregate answers, explicit filters, right-censored open-case treatment, and safe unsupported-query behavior. |
| `tests/test_reporting.py` | Inclusive report filters, open outcome handling, aggregate-only CSV schema, invalid ranges, and PDF output. |
| `tests/test_ui.py` | Rounded terrain aggregation and invalid/missing input handling. |
| `tests/test_v2_intelligence.py` | Score/calibration semantics, OOD support warnings, query parsing, cautious briefing, counterfactual guardrail, and PSI/TVD behavior. |

## Data locations intentionally not delivered

`data/raw/`, `data/interim/`, and `data/processed/` are local data locations and are excluded from source control and the public ZIP. `private_submission/` holds private roster material and is excluded from all public outputs. `.venv/`, Python/Jupyter caches, logs, and package build metadata are generated environment state, not project deliverables.
