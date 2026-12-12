"""Generate global and local SHAP evidence from the saved model and actual sample."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px

from civicsense.config import MODEL_DIR, REPORT_DIR
from civicsense.data import build_training_data
from civicsense.explainability import global_shap_importance, local_shap_reasons, shap_explanations
from civicsense.predict import load_model, predict_requests

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "raw" / "nyc_311_sample.csv"
MODEL_PATH = MODEL_DIR / "civicsense_pipeline.joblib"


def generate_shap_report(raw: pd.DataFrame) -> dict:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Saved model not found at {MODEL_PATH}; train first.")
    model = load_model(MODEL_PATH)
    _, _, labeled, _ = build_training_data(raw)
    explained_sample = labeled.sample(n=min(100, len(labeled)), random_state=42)
    explanation = shap_explanations(
        model, explained_sample, labeled, max_rows=100
    )
    importance = global_shap_importance(explanation)

    scored = predict_requests(model, explained_sample)
    highest_score_index = scored["risk_score"].idxmax()
    local_record = explained_sample.loc[[highest_score_index]]
    local_explanation = shap_explanations(model, local_record, labeled, max_rows=1)
    local_reasons = local_shap_reasons(local_explanation, row=0, top_n=5)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    figures = ROOT / "reports" / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    figure = px.bar(
        importance.head(9).sort_values("mean_absolute_shap"),
        x="mean_absolute_shap",
        y="feature",
        orientation="h",
        labels={
            "mean_absolute_shap": "Mean absolute SHAP value",
            "feature": "Creation-time feature",
        },
        title="Global model attribution on 100 sampled NYC 311 requests",
    )
    figure.write_html(figures / "global_shap_importance.html", include_plotlyjs="cdn")

    lines = [
        "# Explainability Findings",
        "",
        (
            "SHAP values were computed with the fitted pipeline, a 30-row background sample, "
            "and 100 resolved requests from the official-data sample. Categorical inputs were "
            "encoded through the fitted OneHotEncoder category vocabulary and decoded for model "
            "prediction; reported attributions remain grouped by the original feature."
        ),
        "",
        (
            "These values describe fitted-model behavior and are not causal effects, policy "
            "evidence, calibrated probabilities, or guarantees of future service outcomes."
        ),
        "",
        "## Global attribution",
        "",
    ]
    for _, row in importance.head(9).iterrows():
        lines.append(
            f"- **{row['feature']}** — mean absolute SHAP value "
            f"{row['mean_absolute_shap']:.6f}."
        )
    lines.extend(["", "## One local high-score example", ""])
    lines.append(
        "The following attribution signs are for one sampled resolved request with the "
        "highest model score among the 100 explained records; no request identifier is included."
    )
    for _, row in local_reasons.iterrows():
        direction = "pushes score higher" if row["shap_value"] > 0 else "pushes score lower"
        lines.append(
            f"- **{row['feature']}**: {row['shap_value']:+.6f} ({direction})."
        )
    lines.extend(
        [
            "",
            (
                "Positive SHAP values move the model output upward relative to the background "
                "prediction; they do not imply that changing a feature would cause a different outcome."
            ),
        ]
    )
    report = "\n".join(lines)
    (REPORT_DIR / "SHAP_FINDINGS.md").write_text(report, encoding="utf-8")
    result = {
        "explained_rows": len(explained_sample),
        "background_rows": min(30, len(labeled)),
        "global_importance": importance.to_dict(orient="records"),
        "local_reasons": local_reasons.to_dict(orient="records"),
        "score_note": "Uncalibrated model score; not a calibrated probability.",
    }
    (REPORT_DIR / "shap_summary.json").write_text(
        json.dumps(result, indent=2, default=str), encoding="utf-8"
    )
    return result


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Data not found at {DATA_PATH}; run `python -m civicsense.ingest`.")
    raw = pd.read_csv(DATA_PATH, dtype={"unique_key": "string"}, low_memory=False)
    result = generate_shap_report(raw)
    for item in result["global_importance"][:5]:
        print(f"{item['feature']}: {item['mean_absolute_shap']:.6f}")


if __name__ == "__main__":
    main()
