import pandas as pd
import pytest

from civicsense.config import FEATURE_COLUMNS
from civicsense.data import build_training_data, make_features


@pytest.fixture
def request_rows():
    return pd.DataFrame(
        [
            {
                "unique_key": "a",
                "created_date": "2024-01-01T10:00:00",
                "closed_date": "2024-01-31T10:00:00",
                "agency": "DSNY",
                "complaint_type": "Noise",
                "borough": "QUEENS",
                "location_type": "Street",
                "open_data_channel_type": "Online",
                "status": "Closed",
                "due_date": "2024-01-15T10:00:00",
                "resolution_description": "resolved",
                "latitude": "40.7",
                "longitude": "-73.9",
            },
            {
                "unique_key": "b",
                "created_date": "2024-02-01T10:00:00",
                "closed_date": "2024-03-03T10:00:00",
                "agency": "NYPD",
                "complaint_type": "Blocked Driveway",
                "borough": "BRONX",
                "location_type": "Street",
                "open_data_channel_type": "Phone",
                "status": "Closed",
            },
            {
                "unique_key": "c",
                "created_date": "2024-03-01T10:00:00",
                "closed_date": None,
                "agency": "NYPD",
                "complaint_type": "Noise",
                "borough": "MANHATTAN",
                "location_type": None,
                "open_data_channel_type": "Online",
                "status": "Open",
            },
        ]
    )


def test_target_uses_strictly_more_than_30_calendar_days(request_rows):
    features, target, labeled, quality = build_training_data(request_rows)

    assert target.tolist() == [0, 1]
    assert labeled["duration_days"].tolist() == [30.0, 31.0]
    assert len(features) == 2
    assert quality["missing_closed_date_right_censored"] == 1
    assert quality["excluded_from_supervised_outcome"] == 1


def test_features_exclude_outcome_fields_and_keep_unknown_categories(request_rows):
    features = make_features(request_rows.iloc[[2]])

    assert list(features.columns) == FEATURE_COLUMNS
    assert "closed_date" not in features
    assert "due_date" not in features
    assert "status" not in features
    assert "resolution_description" not in features
    assert features.iloc[0]["location_type"] == "Unknown"
    assert features.iloc[0]["created_hour"] == 10


def test_duplicate_ids_and_invalid_date_relationship_are_reported(request_rows):
    duplicate = request_rows.iloc[[0]].copy()
    invalid = request_rows.iloc[[1]].copy()
    invalid.loc[:, "unique_key"] = "invalid"
    invalid.loc[:, "closed_date"] = "2024-01-31T10:00:00"
    data = pd.concat([request_rows, duplicate, invalid], ignore_index=True)

    _, _, _, quality = build_training_data(data)

    assert quality["duplicate_request_ids_removed"] == 1
    assert quality["closed_before_created_invalid"] == 1


def test_prediction_requires_a_valid_creation_timestamp(request_rows):
    invalid = request_rows.iloc[[0]].copy()
    invalid.loc[:, "created_date"] = "not-a-date"

    with pytest.raises(ValueError, match="invalid created_date"):
        make_features(invalid)
