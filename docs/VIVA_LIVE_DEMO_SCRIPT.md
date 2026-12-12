# CivicSense AI — Five-Minute Viva Demo and Team Role Matrix

## Presenter setup

Start the app before the viva, confirm the local dataset and saved pipeline load, and keep the executed notebook and report ready as offline backups. Do not fetch data, retrain, expose private identifiers, or claim official SLA status during the demonstration.

## Choreographed five-minute walkthrough

| Time | Screen/action | Spoken point | Evidence and handoff |
|---|---|---|---|
| 0:00–0:35 | Hero banner and Mission Pulse | “CivicSense AI is a local decision-support research prototype for Idea 03. It ranks cases against a 30-day research benchmark; it is not an official NYC SLA.” | Point to the scientific-integrity notice and sample-volume KPIs. |
| 0:35–1:15 | Data Dictionary / quality context | “We use the official NYC 311 dataset, but only a bounded deterministic sample. Open cases have unknown outcomes and are right-censored.” | Show the 53,000 total, 49,623 resolved, and 3,377 open counts; mention `due_date` is an expected update date. |
| 1:15–2:00 | Live Triage Queue | “Only creation-time features enter the model. The queue is a ranking for human review, not an automated dispatch order.” | Show score, reason/support cues, and queue sorting; do not reveal exact address or request ID. |
| 2:00–2:45 | Ticket Deep Dive | “This case’s leading local reasons describe model associations. They do not prove that the features cause delay.” | Show SHAP drivers and the explicit non-causal counterfactual notice. |
| 2:45–3:30 | Threshold & Calibration Lab | “Thresholds change the precision/recall and workload trade-off. The saved score is uncalibrated.” | Show validation-selected threshold 0.2983 and test AP 0.6009, ROC-AUC 0.9592, F1 0.5408. |
| 3:30–4:10 | Drift Monitor / Equity Audit | “Support and distribution shifts are monitoring signals, not proof of model failure or fairness.” | Explain training-only reference, numeric PSI, categorical TVD, and descriptive group slices. |
| 4:10–5:00 | Notebook and Viva guide | “The notebook reproduces the real-data workflow; the final decision is to keep the system advisory until external validation and governance requirements are met.” | Close with the limitations and future-work section; invite questions. |

## Team role matrix

The available private roster source does not assign individual members to disciplines. The matrix therefore assigns responsibilities by **role**, not by invented person name. The team can map confirmed members to these roles before presenting.

| Role | Demo responsibility | Supporting evidence |
|---|---|---|
| Product and operations presenter | Open with the civic problem, intended user, and human-review boundary | Mission Pulse and Live Triage Queue |
| Data and methodology presenter | Explain official provenance, 30-day target, censoring, feature firewall, and time split | Data Dictionary, quality report, notebook |
| Machine-learning presenter | Explain pipeline choice, candidate selection, threshold, held-out metrics, and uncalibrated scores | Threshold & Calibration Lab, model card |
| Explainability and governance presenter | Explain SHAP association, OOD/drift, fairness-slice caveats, and lack of causal action evidence | Ticket Deep Dive, Drift Monitor, Equity Audit |
| Quality and documentation presenter | Demonstrate test evidence, reproducibility, offline assistant, and known limitations | notebook, test suite, report, viva guide |

If fewer than five members are presenting, combine adjacent responsibilities while preserving the explicit distinction between data design, model evidence, and governance limitations.

## Safe responses to likely questions

- **“Is this an official SLA prediction?”** No. It predicts a fixed research benchmark of more than 30 elapsed calendar days for resolved cases.
- **“Can the app decide a crew dispatch?”** No. The score and SHAP are human-review aids; no treatment evidence supports action-effect estimates.
- **“Why not label open cases as negative?”** Their closure time is unknown; they are right-censored.
- **“Are the displayed scores probabilities?”** No. The trained model is not calibrated.
- **“Does the model generalize to all NYC?”** That is not established by this bounded, deterministic sample.
