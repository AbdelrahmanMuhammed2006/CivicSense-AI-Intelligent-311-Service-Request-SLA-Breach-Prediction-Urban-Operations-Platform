import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from civicsense.data import make_features
from civicsense.explainability import global_shap_importance, local_shap_reasons, shap_explanations
from civicsense.train import make_pipeline


def test_real_shap_values_align_to_original_feature_names():
    rows = pd.DataFrame(
        [
            {"created_date": f"2024-01-0{day}", "agency": agency, "complaint_type": problem, "borough": borough}
            for day, agency, problem, borough in [
                (1, "A", "Noise", "Q"),
                (2, "B", "Plumbing", "B"),
                (3, "A", "Plumbing", "Q"),
                (4, "B", "Noise", "B"),
                (5, "A", "Noise", "M"),
                (6, "B", "Plumbing", "M"),
            ]
        ]
    )
    model = make_pipeline(LogisticRegression(max_iter=1000)).fit(
        make_features(rows), np.array([0, 1, 1, 0, 0, 1])
    )

    explanation = shap_explanations(model, rows.iloc[[0]], rows, max_rows=1)
    global_importance = global_shap_importance(explanation)
    local_reasons = local_shap_reasons(explanation)

    assert set(global_importance["feature"]) == set(make_features(rows).columns)
    assert np.isfinite(explanation.values).all()
    assert not local_reasons.empty
