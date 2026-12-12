"""Shared paths and data/model contracts."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
INTERIM_DATA_DIR = PROJECT_ROOT / "data" / "interim"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"
MODEL_DIR = PROJECT_ROOT / "models"
MODEL_METADATA_DIR = MODEL_DIR / "metadata"
REPORT_DIR = PROJECT_ROOT / "reports" / "generated"

DATASET_ID = "erm2-nwe9"
DATASET_URL = (
    "https://data.cityofnewyork.us/Social-Services/"
    "311-Service-Requests-from-2020-to-Present/erm2-nwe9"
)
API_URL = f"https://data.cityofnewyork.us/resource/{DATASET_ID}.json"
TARGET_THRESHOLD_DAYS = 30
RANDOM_STATE = 42

TEAM_METADATA = {
    "project_name": "CivicSense AI",
    "academic_idea": "Idea 03 — 311 Service Request SLA-Breach Risk",
    "public_credit": "CivicSense AI project team",
    "student_roster_public": False,
}

SOURCE_COLUMNS = [
    "unique_key",
    "created_date",
    "closed_date",
    "due_date",
    "agency",
    "agency_name",
    "complaint_type",
    "descriptor",
    "location_type",
    "incident_zip",
    "borough",
    "status",
    "resolution_description",
    "resolution_action_updated_date",
    "open_data_channel_type",
    "latitude",
    "longitude",
]

CATEGORICAL_FEATURES = [
    "agency",
    "complaint_type",
    "borough",
    "location_type",
    "open_data_channel_type",
]
NUMERIC_FEATURES = [
    "created_hour",
    "created_weekday",
    "created_month",
    "created_is_weekend",
]
FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES
FORBIDDEN_FEATURES = {
    "unique_key",
    "closed_date",
    "due_date",
    "status",
    "resolution_description",
    "resolution_action_updated_date",
    "duration_days",
    "sla_breach",
    "latitude",
    "longitude",
    "incident_zip",
    "agency_name",
    "descriptor",
}
