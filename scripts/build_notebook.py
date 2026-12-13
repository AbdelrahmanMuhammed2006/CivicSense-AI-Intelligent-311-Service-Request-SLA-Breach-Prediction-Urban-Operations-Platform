"""Create and optionally execute the reproducible CivicSense ML notebook."""

from __future__ import annotations

import argparse
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_PATH = ROOT / "notebooks" / "CivicSense_AI_End_to_End_Pipeline.ipynb"

CELLS = [
    (
        "markdown",
        """# CivicSense AI — End-to-End NYC 311 Research Pipeline

**Idea 03 · 311 Service Request SLA-Breach Risk · Advanced supervised classification**

This notebook uses the real, bounded NYC Open Data sample already acquired for the repository. It does not create synthetic training data, download private files, overwrite the saved model, or call a hosted AI service. If `data/raw/nyc_311_sample.csv` is absent, run `python -m civicsense.ingest` from the repository root before executing this notebook.

## Run instructions

**Local (Windows):** activate `.venv`, install `requirements.txt`, run `python -m ipykernel install --sys-prefix --name civicsense`, open this notebook from the repository root, select the `civicsense` kernel, and choose **Restart Kernel and Run All Cells**.

**Local (macOS/Linux):** activate `.venv`, install `requirements.txt`, register the same kernel, open the notebook from the repository root, and run all cells.

**Cloud notebook (Colab/JupyterHub):** clone the public repository, change the working directory to its root, install `requirements.txt`, run the bounded official-data ingestion command if the sample is not present, then open this notebook. Do not upload student records, API credentials, or the private submission folder to a public notebook service. Hosted runtime storage is ephemeral; download only public-safe outputs.

## Six-point defense rubric

| Lens | CivicSense defense |
|---|---|
| What | A creation-time classifier ranks resolved requests against a 30-calendar-day research benchmark. |
| Why | Human reviewers need transparent ways to prioritize investigation of possible delayed cases. |
| Output | Data-quality evidence, chronological evaluation metrics, SHAP associations, telemetry, and a drift diagnostic. |
| Interpretation | Scores are uncalibrated rankings; open cases are outcome-unknown; SHAP is associational. |
| Benefit | Reproducible, bounded decision support that preserves a human review step. |
| Limitations | Deterministic capped sample, right-censoring, no official SLA, no causal intervention data, no production deployment. |

Each section repeats the six lenses in context. Record the exact output from your execution rather than substituting generic claims.""",
    ),
    (
        "markdown",
        """## Section 1 — Problem formulation, civic context, and pre-registered success criteria

**What:** Estimate whether an eventually resolved sampled request closes strictly more than 30 calendar days after creation.

**Why:** This is the project's transparent operational research target, not a city rule or official NYC SLA.

**Output:** Macro F1 and average precision (PR-AUC) are the primary ranking/decision criteria; Brier score and reliability bins are diagnostics only.

**Interpretation:** Threshold selection uses validation data; the latest chronological test period remains untouched for final evaluation.

**Benefit:** The design makes the target and model-selection rule reviewable before reporting results.

**Limitations:** A capped, deterministic sample cannot establish citywide prevalence or a service guarantee.""",
    ),
    (
        "code",
        """import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
from IPython.display import display
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

ROOT = next((p for p in [Path.cwd().resolve(), *Path.cwd().resolve().parents] if (p / "src" / "civicsense").exists()), Path.cwd().resolve())
__import__("os").chdir(ROOT)
if not (ROOT / "src" / "civicsense").exists():
    raise FileNotFoundError("Open the notebook with the repository root as the working directory.")
sys.path.insert(0, str(ROOT / "src"))

from civicsense.assistant import generate_triage_briefing, parse_natural_language_triage_query
from civicsense.config import CATEGORICAL_FEATURES, FEATURE_COLUMNS, NUMERIC_FEATURES
from civicsense.data import build_training_data, clean_records, make_features
from civicsense.drift import build_drift_reference, monitor_drift
from civicsense.explainability import (
    find_counterfactual_interventions,
    local_shap_reasons,
    shap_explanations,
)
from civicsense.predict import (
    build_ood_reference_stats,
    check_input_ood_flags,
    compute_prediction_telemetry,
)
from civicsense.train import chronological_partitions, make_pipeline, select_f1_threshold

DATA_PATH = ROOT / "data" / "raw" / "nyc_311_sample.csv"
METADATA_PATH = ROOT / "data" / "raw" / "nyc_311_sample.metadata.json"
if not DATA_PATH.exists():
    raise FileNotFoundError(f"Real NYC 311 sample not found: {DATA_PATH}")
if not METADATA_PATH.exists():
    raise FileNotFoundError(f"Dataset acquisition manifest not found: {METADATA_PATH}")

source_metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
raw = pd.read_csv(DATA_PATH, dtype={"unique_key": "string"}, low_memory=False)
print(f"Dataset: {source_metadata['dataset_id']} | rows: {len(raw):,} | retrieved: {source_metadata['retrieved_at']}")
print("Target: resolved closure strictly later than creation + 30 calendar days; not an official SLA.")""",
    ),
    (
        "markdown",
        """## Section 2 — Data ingestion, schema contract, and creation-time leakage firewall

**What:** Load the repository's official-source sample and derive exactly nine creation-time features.

**Why:** Operational predictions must use fields available at intake; source fields recorded after resolution leak the answer.

**Output:** The source schema, target definition, and fitted feature contract.

**Interpretation:** IDs, coordinates, due dates, closure, status, resolution text, and outcome-derived fields are excluded.

**Benefit:** The same deterministic feature builder is used by training, batch scoring, and the saved pipeline.

**Limitations:** A field labeled `due_date` is an expected update date in the source metadata, not a verified resolution SLA.""",
    ),
    (
        "code",
        """features, target, labeled, supervised_quality = build_training_data(raw)
cleaned, sample_quality = clean_records(raw)
assert list(features.columns) == FEATURE_COLUMNS
display(pd.DataFrame({"creation-time feature": FEATURE_COLUMNS}))
display(pd.DataFrame([
    {"contract": "target", "definition": "resolved close time > creation time + 30 calendar days"},
    {"contract": "censoring", "definition": "open requests have unknown eventual outcomes and are excluded"},
    {"contract": "official SLA", "definition": "not established; due_date is not treated as a resolution deadline"},
]))
print(f"Eligible resolved rows: {len(labeled):,}; feature shape: {features.shape}; target prevalence: {target.mean():.3%}")""",
    ),
    (
        "markdown",
        """## Section 3 — Data quality, missingness, and outlier diagnostics

**What:** Measure cleaning, missingness, invalid dates, right-censoring, and resolution-time extremes.

**Why:** Data defects and open outcomes can create misleading labels or biased summaries.

**Output:** Measured quality counts and the IQR diagnostic for non-negative resolved durations.

**Interpretation:** High-duration observations are retained and inspected; no rows are deleted just because they are statistical outliers.

**Benefit:** The notebook makes missingness and the target's eligible population visible.

**Limitations:** An IQR fence is a descriptive screen, not proof that a record is erroneous.""",
    ),
    (
        "code",
        """display(pd.DataFrame(
    [{"quality measure": key, "value": value} for key, value in supervised_quality.items()
     if not isinstance(value, (dict, list))]
))
duration = pd.to_numeric(labeled["duration_days"], errors="coerce").dropna()
duration = duration.loc[duration >= 0]
q1, q3 = duration.quantile([0.25, 0.75])
upper_fence = q3 + 1.5 * (q3 - q1)
display(pd.DataFrame([{
    "valid resolved durations": len(duration),
    "median calendar days": duration.median(),
    "Q1 days": q1,
    "Q3 days": q3,
    "IQR upper fence": upper_fence,
    "above fence, retained": int((duration > upper_fence).sum()),
    "open/right-censored records": int(cleaned["closed_date"].isna().sum()),
    "handling": "diagnose and retain; no blind row deletion or unvalidated cap",
}]))""",
    ),
    (
        "markdown",
        """## Section 4 — Evidence-driven exploratory data analysis

**What:** Compare supported borough and complaint groups, plus creation-hour patterns.

**Why:** Describe sample structure and inform operations hypotheses without presenting correlations as causes.

**Output:** Support-counted tables and interactive charts generated from resolved sample records.

**Interpretation:** Every rate is conditional on this bounded sample and a group support threshold.

**Benefit:** Examiners can trace the measured pattern to its denominator.

**Limitations:** The deterministic acquisition is not random or citywide-representative.""",
    ),
    (
        "code",
        """borough_eda = (
    labeled.groupby("borough", dropna=False)
    .agg(resolved_count=("sla_breach", "size"), benchmark_rate=("sla_breach", "mean"))
    .sort_values("resolved_count", ascending=False)
)
complaint_eda = (
    labeled.groupby("complaint_type", dropna=False)
    .agg(resolved_count=("sla_breach", "size"), benchmark_rate=("sla_breach", "mean"))
    .query("resolved_count >= 100")
    .sort_values("benchmark_rate", ascending=False)
)
display(borough_eda)
display(complaint_eda.head(12))
eda_features = features.copy()
eda_features["sla_breach"] = target.to_numpy()
eda_features["weekday_name"] = labeled["created_date"].dt.day_name().to_numpy()
hourly = eda_features.groupby("created_hour", as_index=False).agg(
    resolved_count=("sla_breach", "size"), benchmark_rate=("sla_breach", "mean")
)
display(px.bar(borough_eda.reset_index(), x="borough", y="benchmark_rate", hover_data=["resolved_count"],
               title="Resolved-sample 30-day benchmark rate by borough (descriptive)"))
display(px.line(hourly, x="created_hour", y="benchmark_rate", markers=True,
                title="Resolved-sample benchmark rate by creation hour"))""",
    ),
    (
        "markdown",
        """## Section 5 — Chronological split and post-split pipeline fitting

**What:** Keep identical creation timestamps together in chronological train, validation, and test partitions.

**Why:** Random splits can leak time-neighbor patterns; preprocessing must learn only from training data.

**Output:** A majority baseline and a HistGradientBoosting pipeline fitted on the training partition only.

**Interpretation:** Validation scores choose the F1 threshold; the test set is not used for model selection.

**Benefit:** The notebook demonstrates an auditable temporal evaluation path.

**Limitations:** This lightweight notebook candidate is a reproducible demonstration and does not replace the independently versioned saved pipeline.""",
    ),
    (
        "code",
        """partitions, split_boundaries = chronological_partitions(features, target, labeled)
x_train, y_train, train_dates = partitions["train"]
x_validation, y_validation, validation_dates = partitions["validation"]
x_test, y_test, test_dates = partitions["test"]
display(pd.DataFrame(split_boundaries).T)

baseline = make_pipeline(DummyClassifier(strategy="most_frequent"))
baseline.fit(x_train, y_train)
candidate = make_pipeline(HistGradientBoostingClassifier(
    max_iter=100, max_leaf_nodes=15, l2_regularization=1.0, random_state=42
))
started = time.perf_counter()
candidate.fit(x_train, y_train)
print(f"Training-only pipeline fit time: {time.perf_counter() - started:.2f} seconds")
validation_scores = candidate.predict_proba(x_validation)[:, 1]
baseline_scores = baseline.predict_proba(x_validation)[:, 1]
decision_threshold = select_f1_threshold(candidate, x_validation, y_validation)
display(pd.DataFrame([
    {"candidate": "majority baseline", "validation PR-AUC": average_precision_score(y_validation, baseline_scores)},
    {"candidate": "HistGradientBoosting", "validation PR-AUC": average_precision_score(y_validation, validation_scores)},
]))
print(f"F1-maximizing threshold chosen on validation only: {decision_threshold:.4f}")""",
    ),
    (
        "markdown",
        """## Section 6 — Held-out metrics, operating threshold, and calibration diagnostics

**What:** Evaluate the selected training-only candidate once on the latest chronological test period.

**Why:** PR-AUC and Macro F1 reflect imbalanced classification; Brier score and reliability bins expose probability-quality limits.

**Output:** Holdout confusion matrix, PR-AUC, ROC-AUC, precision, recall, F1, Macro F1, Brier score, and ECE.

**Interpretation:** The raw `predict_proba` output is not calibrated; Brier/ECE are diagnostics, not a calibration claim.

**Benefit:** The examiner can assess thresholded errors and ranking quality separately.

**Limitations:** This sample-specific holdout is not external validation; the threshold remains the one selected on validation.""",
    ),
    (
        "code",
        """test_scores = candidate.predict_proba(x_test)[:, 1]
test_predictions = (test_scores >= decision_threshold).astype(int)
confusion = confusion_matrix(y_test, test_predictions, labels=[0, 1])
test_metrics = {
    "test rows": len(y_test),
    "threshold (validation-selected)": decision_threshold,
    "precision": precision_score(y_test, test_predictions, zero_division=0),
    "recall": recall_score(y_test, test_predictions, zero_division=0),
    "F1": f1_score(y_test, test_predictions, zero_division=0),
    "Macro F1": f1_score(y_test, test_predictions, average="macro", zero_division=0),
    "PR-AUC / average precision": average_precision_score(y_test, test_scores),
    "ROC-AUC": roc_auc_score(y_test, test_scores),
    "Raw-score Brier diagnostic (not calibrated)": brier_score_loss(y_test, test_scores),
}
display(pd.Series(test_metrics, name="chronological holdout"))
display(pd.DataFrame(confusion, index=["Actual 0", "Actual 1"], columns=["Predicted 0", "Predicted 1"]))
calibration_rows = []
for lower, upper in zip(np.linspace(0, 0.8, 5), np.linspace(0.2, 1.0, 5)):
    mask = (test_scores >= lower) & (test_scores < upper if upper < 1 else test_scores <= upper)
    if mask.any():
        calibration_rows.append({
            "lower": lower, "upper": upper, "count": int(mask.sum()),
            "mean raw score": float(test_scores[mask].mean()),
            "observed positive rate": float(y_test.to_numpy()[mask].mean()),
        })
calibration_table = pd.DataFrame(calibration_rows)
ece = float(sum(
    row["count"] / len(y_test) * abs(row["mean raw score"] - row["observed positive rate"])
    for row in calibration_rows
))
test_metrics["ECE diagnostic"] = ece
display(calibration_table)
display(px.scatter(calibration_table, x="mean raw score", y="observed positive rate", size="count",
                   title="Reliability diagnostic; scores remain uncalibrated"))
print("Calibration status: not calibrated; do not interpret raw scores as probabilities.")""",
    ),
    (
        "markdown",
        """## Section 7 — Explainability with local and global SHAP evidence

**What:** Estimate permutation-SHAP attributions for a small sample of real held-out resolved requests.

**Why:** Local reason codes help reviewers inspect which intake features influence the fitted model output.

**Output:** Global mean absolute attribution and three local drivers for one example, without request IDs.

**Interpretation:** SHAP describes predictive association relative to a background sample.

**Benefit:** The model's ranking can be inspected rather than treated as a black box.

**Limitations:** Feature attribution is not causal evidence, an intervention effect, or a guaranteed explanation of service delay.""",
    ),
    (
        "code",
        """ordered_labeled = labeled.sort_values("created_date", kind="stable").reset_index(drop=True)
test_start = len(x_train) + len(x_validation)
train_records = ordered_labeled.iloc[:len(x_train)].copy()
test_records = ordered_labeled.iloc[test_start:].copy()
shap_sample = test_records.head(min(5, len(test_records)))
explanation = shap_explanations(candidate, shap_sample, train_records, max_rows=5)
local_drivers = local_shap_reasons(explanation, row=0, top_n=3)
display(local_drivers)
shap_values = pd.DataFrame(explanation.values, columns=FEATURE_COLUMNS)
global_attribution = (
    shap_values.abs().mean().sort_values(ascending=False)
    .rename("mean_absolute_shap").rename_axis("feature").reset_index()
)
display(global_attribution)
display(px.bar(global_attribution, x="mean_absolute_shap", y="feature", orientation="h",
               title="Global permutation-SHAP attribution on a small held-out sample"))
print("Interpretation: attribution signs describe model output movement, not the effect of changing a feature.")""",
    ),
    (
        "markdown",
        """## Section 8 — Human-reviewed operations, support warnings, and drift monitoring

**What:** Rank a small subset of currently open sample requests, flag sparse/unseen intake support, and compare distributions.

**Why:** A deployment-oriented workflow needs explicit out-of-support and distribution-shift guardrails.

**Output:** Uncalibrated queue scores, deterministic natural-language filters, support warnings, PSI/TVD, and a supervisor briefing.

**Interpretation:** Open-case outcomes remain unknown; drift is a monitoring signal; no intervention is supported by this dataset.

**Benefit:** The final artifact connects analysis to bounded operational review without automating case actions.

**Limitations:** This is an offline sample comparison, not live monitoring or evidence of model decay; no official SLA or causal action effect is available.""",
    ),
    (
        "code",
        """ood_reference = build_ood_reference_stats(x_train)
training_scores = candidate.predict_proba(x_train)[:, 1]
reference_features = x_train.copy()
reference_features["raw_model_score"] = training_scores
drift_reference = build_drift_reference(
    reference_features,
    numeric_features=[*NUMERIC_FEATURES, "raw_model_score"],
    categorical_features=CATEGORICAL_FEATURES,
)
incoming_features = x_test.head(min(1000, len(x_test))).copy()
incoming_features["raw_model_score"] = test_scores[:len(incoming_features)]
drift_report = monitor_drift(incoming_features, drift_reference)
display(pd.Series({
    "overall PSI severity": drift_report["overall_severity"],
    "categorical shift detected": drift_report["categorical_shift_detected"],
    "interpretation": drift_report["interpretation"],
}))
display(pd.DataFrame([
    {"feature": name, **values} for name, values in drift_report["numeric"].items()
]))
display(pd.DataFrame([
    {"feature": name, **values} for name, values in drift_report["categorical"].items()
]))

open_cases = cleaned.loc[cleaned["closed_date"].isna() & cleaned["created_date"].notna()].head(100).copy()
if not open_cases.empty:
    open_features = make_features(open_cases)
    open_scores = candidate.predict_proba(open_features)[:, 1]
    telemetry = compute_prediction_telemetry(float(open_scores[0]), threshold=decision_threshold, calibrated=False)
    ood_flags = check_input_ood_flags(open_cases.iloc[0].to_dict(), ood_reference)
    counterfactuals = find_counterfactual_interventions(candidate, open_cases.iloc[0].to_dict())
    briefing = generate_triage_briefing(
        open_cases.iloc[0].to_dict(), telemetry, local_drivers.to_dict(orient="records"), counterfactuals
    )
    queue_preview = open_cases[["complaint_type", "borough", "agency"]].copy()
    queue_preview["raw_model_score"] = open_scores
    display(queue_preview.sort_values("raw_model_score", ascending=False).head(10))
    print("First record support flags:", ood_flags)
    display(pd.Series(briefing))
    query = parse_natural_language_triage_query(
        "Show critical Bronx tickets after 9 PM on weekends",
        ["MANHATTAN", "BROOKLYN", "QUEENS", "BRONX", "STATEN ISLAND"],
        labeled["complaint_type"].dropna().astype(str).unique().tolist(),
    )
    display(pd.Series(query))
else:
    print("No open records occur in the local acquisition; unknown outcomes are not fabricated.")""",
    ),
    (
        "markdown",
        """## Reproducibility and responsible-use closeout

The notebook fits its candidate pipeline in memory and does **not** overwrite `models/civicsense_pipeline.joblib`. Rerunning from the first cell reloads the same local official-source sample and repeats the chronological split. To change the dataset, document the new acquisition window and manifest before comparing metrics. Never convert an uncalibrated score into a probability label; never call the 30-day project threshold an official SLA; never treat SHAP or counterfactual input edits as causal interventions. No automated dispatch or public-service decision is made.""",
    ),
]


def build_notebook(execute: bool) -> None:
    NOTEBOOK_PATH.parent.mkdir(parents=True, exist_ok=True)
    notebook = nbformat.v4.new_notebook()
    notebook["metadata"] = {
        "kernelspec": {
            "display_name": "CivicSense Python",
            "language": "python",
            "name": "civicsense",
        },
        "language_info": {"name": "python", "version": "3.12"},
    }
    notebook.cells = [
        nbformat.v4.new_markdown_cell(source)
        if kind == "markdown"
        else nbformat.v4.new_code_cell(source)
        for kind, source in CELLS
    ]
    nbformat.validate(notebook)
    if execute:
        notebook = NotebookClient(
            notebook,
            timeout=900,
            kernel_name="civicsense",
            resources={"metadata": {"path": str(ROOT)}},
            allow_errors=False,
        ).execute()
    nbformat.write(notebook, NOTEBOOK_PATH)
    print(f"{'Executed' if execute else 'Created'} {NOTEBOOK_PATH}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="Execute every notebook cell.")
    build_notebook(execute=parser.parse_args().execute)
