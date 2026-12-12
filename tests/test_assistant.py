import pandas as pd
import pytest

from civicsense.assistant import answer_question


@pytest.fixture
def local_records():
    return pd.DataFrame(
        [
            {
                "unique_key": "id-1",
                "created_date": "2024-01-01",
                "closed_date": "2024-02-05",
                "duration_days": 35.0,
                "sla_breach": 1,
                "borough": "BROOKLYN",
                "complaint_type": "Noise",
            },
            {
                "unique_key": "id-2",
                "created_date": "2024-01-02",
                "closed_date": "2024-01-12",
                "duration_days": 10.0,
                "sla_breach": 0,
                "borough": "BROOKLYN",
                "complaint_type": "Noise",
            },
            {
                "unique_key": "id-3",
                "created_date": "2024-01-03",
                "closed_date": "2024-02-17",
                "duration_days": 45.0,
                "sla_breach": 1,
                "borough": "QUEENS",
                "complaint_type": "Sanitation",
            },
            {
                "unique_key": "id-4",
                "created_date": "2024-01-04",
                "closed_date": None,
                "duration_days": float("nan"),
                "sla_breach": pd.NA,
                "borough": "QUEENS",
                "complaint_type": "Noise",
            },
            {
                "unique_key": "id-5",
                "created_date": "2024-01-05",
                "closed_date": "2024-02-04",
                "duration_days": 30.0,
                "sla_breach": 0,
                "borough": "BROOKLYN",
                "complaint_type": "Sanitation",
            },
        ]
    )


def test_assistant_answers_benchmark_questions_with_aggregate_evidence(local_records):
    reply = answer_question("Which borough has the highest 30-day benchmark rate?", local_records)

    assert "not an official NYC SLA" in reply.text
    assert "Benchmark rates by borough" in reply.evidence_label
    assert reply.evidence.iloc[0]["borough"] == "QUEENS"
    assert "unique_key" not in reply.evidence


def test_assistant_filters_explicit_location_and_keeps_open_unknown(
    local_records,
):
    reply = answer_question("What is the breach rate in Brooklyn?", local_records)
    open_reply = answer_question("How many requests are still open in Queens?", local_records)

    assert "33.3% of 3" in reply.text
    assert "not an official NYC SLA rate" in reply.text
    assert "1 of 2" in open_reply.text
    assert "unknown, not negative labels" in open_reply.text


def test_assistant_returns_real_volume_evidence_and_safe_fallback(local_records):
    volume = answer_question("Which borough has the most requests?", local_records)
    open_by_borough = answer_question("How many requests are open by borough?", local_records)
    unsupported = answer_question("What is the weather tomorrow?", local_records)

    assert "BROOKLYN has the most sampled requests" in volume.text
    assert volume.evidence.iloc[0]["request_count"] == 3
    assert open_by_borough.evidence_label == "Open requests by borough"
    assert int(open_by_borough.evidence.iloc[0]["open_count"]) == 1
    assert "locally loaded sample" in unsupported.text


def test_assistant_handles_empty_question_and_missing_model(local_records):
    empty = answer_question(" ", local_records)
    model_missing = answer_question("Show the highest risk open requests", local_records)

    assert "Enter a question" in empty.text
    assert "saved model is not available" in model_missing.text
