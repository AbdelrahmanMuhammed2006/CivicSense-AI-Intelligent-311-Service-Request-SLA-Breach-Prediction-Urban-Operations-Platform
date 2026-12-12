from datetime import date

import pandas as pd
import pytest

from civicsense.reporting import (
    aggregate_report_csv,
    generate_report_pdf,
    summarize_filtered_requests,
)


@pytest.fixture
def report_records():
    return pd.DataFrame(
        [
            {
                "unique_key": "id-1",
                "created_date": "2024-01-01",
                "closed_date": "2024-02-05",
                "sla_breach": 1,
                "duration_days": 35.0,
                "borough": "BROOKLYN",
                "complaint_type": "Noise",
                "latitude": 40.7,
            },
            {
                "unique_key": "id-2",
                "created_date": "2024-01-02",
                "closed_date": "2024-01-12",
                "sla_breach": 0,
                "duration_days": 10.0,
                "borough": "BROOKLYN",
                "complaint_type": "Noise",
                "latitude": 40.7,
            },
            {
                "unique_key": "id-3",
                "created_date": "2024-01-03",
                "closed_date": "2024-02-17",
                "sla_breach": 1,
                "duration_days": 45.0,
                "borough": "QUEENS",
                "complaint_type": "Sanitation",
                "latitude": 40.8,
            },
            {
                "unique_key": "id-4",
                "created_date": "2024-01-04",
                "closed_date": None,
                "sla_breach": pd.NA,
                "duration_days": float("nan"),
                "borough": "QUEENS",
                "complaint_type": "Noise",
                "latitude": 40.8,
            },
            {
                "unique_key": "id-5",
                "created_date": "2024-01-05",
                "closed_date": "2024-02-04",
                "sla_breach": 0,
                "duration_days": 30.0,
                "borough": "BROOKLYN",
                "complaint_type": "Sanitation",
                "latitude": 40.7,
            },
            {
                "unique_key": "id-6",
                "created_date": "2024-01-06",
                "closed_date": "2024-01-05",
                "sla_breach": pd.NA,
                "duration_days": float("nan"),
                "borough": "QUEENS",
                "complaint_type": "Noise",
                "latitude": 40.8,
            },
        ]
    )


def test_report_filters_are_inclusive_and_keep_open_outcomes_unknown(report_records):
    summary, boroughs, categories = summarize_filtered_requests(
        report_records,
        start_date=date(2024, 1, 2),
        end_date=date(2024, 1, 4),
    )

    assert summary["request_count"] == 3
    assert summary["resolved_count"] == 2
    assert summary["outcome_unknown_count"] == 1
    assert summary["benchmark_breach_count"] == 1
    assert summary["benchmark_rate"] == 0.5
    assert summary["median_resolution_days"] == 27.5
    assert boroughs["request_count"].sum() == 3
    assert categories["request_count"].sum() == 3


def test_report_csv_contains_only_aggregate_fields(report_records):
    summary, boroughs, categories = summarize_filtered_requests(
        report_records, borough="BROOKLYN", complaint_type="Noise"
    )
    exported = aggregate_report_csv(summary, boroughs, categories).decode("utf-8")

    assert summary["request_count"] == 2
    assert summary["resolved_count"] == 2
    assert "created_from,created_to,selected_borough,selected_complaint_type" in exported
    assert "unique_key" not in exported
    assert "latitude" not in exported
    assert "id-1" not in exported
    assert "BROOKLYN" in exported
    assert "Noise" in exported


def test_report_rejects_reversed_date_range_and_generates_pdf(report_records):
    with pytest.raises(ValueError, match="on or before"):
        summarize_filtered_requests(
            report_records,
            start_date=date(2024, 1, 5),
            end_date=date(2024, 1, 1),
        )

    summary, boroughs, categories = summarize_filtered_requests(report_records)
    assert summary["outcome_unknown_count"] == 1
    assert summary["invalid_outcome_count"] == 1
    pdf = generate_report_pdf(summary, boroughs, categories)

    assert pdf.startswith(b"%PDF-")
    assert b"%%EOF" in pdf[-1024:]
