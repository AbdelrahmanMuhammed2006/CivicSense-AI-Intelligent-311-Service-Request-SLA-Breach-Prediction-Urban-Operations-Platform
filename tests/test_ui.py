from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from civicsense.ui import TOP_LEVEL_SECTIONS, build_urban_terrain


def test_urban_terrain_aggregates_supported_resolved_cells_only():
    records = pd.DataFrame(
        {
            "latitude": [40.71] * 8 + [40.71, 41.5],
            "longitude": [-74.0] * 8 + [-74.0, -74.0],
            "created_date": ["2024-01-01"] * 10,
            "duration_days": [10, 12, 14, 16, 18, 20, 32, 40, None, 18],
            "sla_breach": [0, 0, 0, 0, 0, 0, 1, 1, None, 0],
            "borough": ["Manhattan"] * 10,
        }
    )

    terrain = build_urban_terrain(records, min_cell_records=8)

    assert len(terrain) == 1
    cell = terrain.iloc[0]
    assert cell["request_count"] == 8
    assert cell["benchmark_rate"] == pytest.approx(0.25)
    assert cell["median_resolution_days"] == pytest.approx(17.0)
    assert cell["creation_year"] == 2024
    assert cell["latitude_cell"] == 40.71
    assert cell["longitude_cell"] == -74.0


def test_urban_terrain_rejects_missing_fields_and_invalid_support():
    with pytest.raises(ValueError, match="missing required fields"):
        build_urban_terrain(pd.DataFrame({"latitude": [40.7]}))

    with pytest.raises(ValueError, match="must be positive"):
        build_urban_terrain(pd.DataFrame(columns=[
            "latitude",
            "longitude",
            "created_date",
            "duration_days",
            "sla_breach",
            "borough",
        ]), min_cell_records=0)


def test_streamlit_app_loads_each_primary_section():
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(app_path)).run()

    assert not app.exception
    for section in TOP_LEVEL_SECTIONS:
        app.radio(key="primary_section").set_value(section).run()
        assert not app.exception
