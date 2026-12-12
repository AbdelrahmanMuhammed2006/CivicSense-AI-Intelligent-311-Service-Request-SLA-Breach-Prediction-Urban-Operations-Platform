import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from civicsense.config import FEATURE_COLUMNS
from civicsense.data import make_features
from civicsense.predict import load_model, predict_requests
from civicsense.train import (
    chronological_partitions,
    make_pipeline,
    timestamp_aware_cv_splits,
)


def test_pipeline_handles_unseen_categories_and_returns_valid_scores():
    train_rows = pd.DataFrame(
        [
            {"created_date": "2024-01-01", "agency": "A", "complaint_type": "X", "borough": "Q"},
            {"created_date": "2024-01-02", "agency": "A", "complaint_type": "Y", "borough": "Q"},
            {"created_date": "2024-01-03", "agency": "B", "complaint_type": "X", "borough": "B"},
            {"created_date": "2024-01-04", "agency": "B", "complaint_type": "Y", "borough": "B"},
        ]
    )
    train_features = make_features(train_rows)
    assert list(train_features.columns) == FEATURE_COLUMNS
    labels = np.array([0, 1, 0, 1])
    model = make_pipeline(LogisticRegression(max_iter=1000)).fit(train_features, labels)
    prediction = predict_requests(
        model,
        pd.DataFrame(
            [{
                "created_date": "2024-01-05",
                "agency": "new agency",
                "complaint_type": "new complaint",
                "borough": "new borough",
            }]
        ),
    )

    assert prediction["risk_score"].between(0, 1).all()
    assert prediction.iloc[0]["risk_category"] in {"Lower", "Elevated", "Higher"}
    assert "not a calibrated probability" in prediction.iloc[0]["score_interpretation"]


def test_serialized_pipeline_reload_preserves_predictions(tmp_path):
    import joblib

    rows = pd.DataFrame(
        [
            {"created_date": f"2024-01-0{day}", "agency": "A", "complaint_type": "X", "borough": "Q"}
            for day in range(1, 5)
        ]
    )
    model = make_pipeline(LogisticRegression(max_iter=1000)).fit(
        make_features(rows), np.array([0, 1, 0, 1])
    )
    artifact = tmp_path / "pipeline.joblib"
    joblib.dump(model, artifact)
    restored = load_model(artifact)

    original_scores = predict_requests(model, rows)["risk_score"].to_numpy()
    restored_scores = predict_requests(restored, rows)["risk_score"].to_numpy()
    np.testing.assert_allclose(original_scores, restored_scores)


def test_chronological_partitions_do_not_shuffle_time():
    rows = pd.DataFrame(
        {"created_date": pd.date_range("2024-01-01", periods=12, freq="D")}
    )
    features = pd.DataFrame({"value": range(12)})
    target = pd.Series([0, 1] * 6)

    partitions, boundaries = chronological_partitions(
        features, target, rows, train_fraction=0.5, validation_fraction=0.25
    )
    train_dates = partitions["train"][2]["created_date"]
    validation_dates = partitions["validation"][2]["created_date"]
    test_dates = partitions["test"][2]["created_date"]

    assert train_dates.max() < validation_dates.min()
    assert validation_dates.max() < test_dates.min()
    assert boundaries["train"]["rows"] == 6
    assert boundaries["test"]["rows"] == 3


def test_identical_timestamps_stay_in_one_partition_and_cv_fold():
    dates = pd.Series(
        [
            pd.Timestamp("2024-01-01"),
            pd.Timestamp("2024-01-01"),
            *pd.date_range("2024-01-02", periods=10, freq="D"),
        ]
    )
    rows = pd.DataFrame({"created_date": dates})
    features = pd.DataFrame({"value": range(len(rows))})
    target = pd.Series([0, 1] * 6)
    partitions, _ = chronological_partitions(
        features, target, rows, train_fraction=0.5, validation_fraction=0.25
    )
    assert partitions["train"][2]["created_date"].max() < partitions["validation"][2]["created_date"].min()
    assert partitions["validation"][2]["created_date"].max() < partitions["test"][2]["created_date"].min()

    folds = timestamp_aware_cv_splits(dates.iloc[:8], n_splits=2)
    for train_indices, validation_indices in folds:
        assert dates.iloc[train_indices].max() < dates.iloc[validation_indices].min()
