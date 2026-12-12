# CivicSense AI Architecture

## System and data/model flow

```mermaid
flowchart LR
    A[NYC Open Data Socrata API] -->|bounded selected-field queries| B[Local raw CSV + retrieval manifest]
    B --> C[Cleaning and quality audit]
    C --> D{Valid creation and closure dates?}
    D -->|No / unresolved| E[Exclude from supervised target; keep open outcomes unknown]
    D -->|Yes| F[30-day research benchmark label]
    F --> G[Creation-time feature contract]
    G --> H[Chronological train / validation / test]
    H --> I[Baseline and 3 classifiers]
    I --> J[Timestamp-grouped TimeSeriesSplit tuning on training period]
    J --> K[Validation model selection and threshold]
    K --> L[Untouched test evaluation]
    L --> M[Serialized preprocessing + classifier pipeline]
    M --> N[Streamlit app]
    N --> O[Dashboard, explorer, risk queue, case/prediction]
    N --> P[Model evaluation and data quality]
    N --> Q[Permutation-SHAP global/local reason codes]
    N --> R[Bounded NYC map and deterministic local analytics]
    N --> S[Filtered aggregate PDF and CSV reports]
```

## Acquisition and outcome-label flow

```mermaid
flowchart TD
    A[Quarter-bounded Socrata queries] --> B[Raw CSV and retrieval manifest]
    B --> C[Schema, missingness, duplicate, date, and coordinate checks]
    C --> D{Valid creation and closure timestamps?}
    D -->|No closure timestamp| E[Right-censored: retain as outcome unknown]
    D -->|Invalid date relationship| F[Exclude invalid outcome]
    D -->|Valid resolved record| G[Elapsed calendar days]
    G --> H{More than 30 days?}
    H -->|Yes| I[Research benchmark positive]
    H -->|No| J[Research benchmark negative]
    I --> K[Creation-time feature contract]
    J --> K
```

## Model, evaluation, and explanation flow

```mermaid
flowchart LR
    A[Creation-time features] --> B[Training-fitted preprocessing]
    B --> C[Baseline, Logistic Regression, Extra Trees, HistGradientBoosting]
    C --> D[Timestamp-grouped temporal CV on training period]
    D --> E[Validation comparison and F1 threshold]
    E --> F[Refit selected pipeline on train plus validation]
    F --> G[One untouched chronological test evaluation]
    G --> H[Serialized complete pipeline]
    H --> I[Streamlit scores and local case explanations]
    H --> J[Global and local permutation SHAP]
```

## User navigation

The Streamlit sidebar provides the Executive Dashboard, Complaint Explorer, Risk Prioritization Queue, Case Investigation, Prediction Studio, Batch Prediction Center, Model Evaluation, Reports Center, Explainability Lab, Urban Intelligence Map, Data Quality, and Grounded Analytics Assistant.

## Agent and AI boundary

The current assistant is deterministic and local: a small set of explicit handlers calculates values from loaded source records and calls the saved classifier only for risk-ranking questions. It uses no hosted LLM, external retrieval, or autonomous agent framework. Responses disclose the sample and target limitations. Optional LLM, RAG, and multi-agent workflows are not implemented.

## Deployment

Only a reproducible local Streamlit launch is currently supported. The assistant uses deterministic local handlers, not a hosted LLM. No hosted deployment, database, authentication, paid service, or external agent workflow is configured.
