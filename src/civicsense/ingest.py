"""Bounded, reproducible acquisition from the official NYC Open Data API."""

from __future__ import annotations

import argparse
import json
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from civicsense.config import API_URL, DATASET_ID, DATASET_URL, RAW_DATA_DIR, SOURCE_COLUMNS

LOGGER = logging.getLogger("civicsense.ingest")
DEFAULT_ROWS_PER_QUARTER = 2500
DEFAULT_OPEN_ROWS = 3000
REQUEST_TIMEOUT_SECONDS = 60


def _quarter_windows(start_year: int = 2020, end_year: int = 2024):
    for year in range(start_year, end_year + 1):
        for quarter in range(1, 5):
            month = 1 + (quarter - 1) * 3
            start = datetime(year, month, 1)
            if quarter == 4:
                end = datetime(year + 1, 1, 1)
            else:
                end = datetime(year, month + 3, 1)
            yield start, end


def fetch_quarter(
    session: requests.Session, start: datetime, end: datetime, limit: int
) -> list[dict[str, Any]]:
    """Fetch a deterministic end-of-quarter slice with only the project's selected fields."""
    params = {
        "$select": ",".join(SOURCE_COLUMNS),
        "$where": (
            f"created_date >= '{start:%Y-%m-%dT%H:%M:%S}' "
            f"AND created_date < '{end:%Y-%m-%dT%H:%M:%S}'"
        ),
        "$order": "created_date DESC, unique_key ASC",
        "$limit": limit,
    }
    response = session.get(API_URL, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list):
        raise TypeError("NYC Open Data API returned an unexpected response shape.")
    return payload


def fetch_recent_open(
    session: requests.Session, limit: int = DEFAULT_OPEN_ROWS, days: int = 30
) -> list[dict[str, Any]]:
    """Fetch a bounded slice of recent open requests for the live investigation queue."""
    end = datetime.now()
    start = end - timedelta(days=days)
    params = {
        "$select": ",".join(SOURCE_COLUMNS),
        "$where": (
            f"created_date >= '{start:%Y-%m-%dT%H:%M:%S}' "
            "AND closed_date IS NULL"
        ),
        "$order": "created_date DESC, unique_key ASC",
        "$limit": limit,
    }
    response = session.get(API_URL, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list):
        raise TypeError("NYC Open Data API returned an unexpected open-request response.")
    return payload


def acquire_sample(
    rows_per_quarter: int = DEFAULT_ROWS_PER_QUARTER,
    open_rows: int = DEFAULT_OPEN_ROWS,
    start_year: int = 2020,
    end_year: int = 2024,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    if rows_per_quarter < 1 or open_rows < 0:
        raise ValueError("Row limits must be positive (open_rows may be zero).")
    session = requests.Session()
    session.headers.update({"User-Agent": "CivicSense-AI/0.1 academic research"})
    retries = Retry(
        total=4,
        backoff_factor=0.6,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retries))
    all_rows: list[dict[str, Any]] = []
    window_counts: list[dict[str, Any]] = []

    for start, end in _quarter_windows(start_year, end_year):
        rows = fetch_quarter(session, start, end, rows_per_quarter)
        all_rows.extend(rows)
        window_counts.append(
            {
                "start": start.isoformat(),
                "end_exclusive": end.isoformat(),
                "rows_returned": len(rows),
                "selection": "latest creation timestamps in quarter, capped by row limit",
            }
        )
        LOGGER.info("Fetched %s rows for %s Q%s", len(rows), start.year, (start.month - 1) // 3 + 1)
        time.sleep(0.2)

    if open_rows:
        open_records = fetch_recent_open(session, open_rows)
        all_rows.extend(open_records)
        window_counts.append(
            {
                "start": (datetime.now() - timedelta(days=30)).isoformat(),
                "end_exclusive": datetime.now().isoformat(),
                "rows_returned": len(open_records),
                "selection": "latest currently open requests from the trailing 30 days",
            }
        )

    frame = pd.DataFrame.from_records(all_rows)
    if frame.empty:
        raise ValueError("NYC Open Data returned no records for the requested windows.")
    for column in SOURCE_COLUMNS:
        if column not in frame.columns:
            frame[column] = pd.NA
    frame = frame.loc[:, SOURCE_COLUMNS]
    duplicate_count = int(frame["unique_key"].duplicated(keep="first").sum())
    frame = frame.drop_duplicates(subset=["unique_key"], keep="first")

    metadata = {
        "dataset_id": DATASET_ID,
        "dataset_title": "311 Service Requests from 2020 to Present",
        "publisher": "NYC Open Data / City of New York",
        "dataset_url": DATASET_URL,
        "api_url": API_URL,
        "retrieved_at": datetime.now().astimezone().isoformat(),
        "retrieval_method": "Socrata API, selected columns and bounded quarter windows",
        "rows_per_quarter_limit": rows_per_quarter,
        "recent_open_rows_limit": open_rows,
        "rows_before_duplicate_removal": len(all_rows),
        "duplicate_request_ids_removed": duplicate_count,
        "rows_saved": len(frame),
        "selected_columns": SOURCE_COLUMNS,
        "windows": window_counts,
        "selection_limitations": (
            "This is a capped, deterministic end-of-quarter sample, not a random "
            "or citywide-representative sample. The separate open-case slice is limited "
            "to recent requests and is not used as labeled training data."
        ),
    }
    return frame, metadata


def save_sample(
    frame: pd.DataFrame, metadata: dict[str, Any], output: Path, force: bool = False
) -> None:
    manifest_path = output.with_suffix(".metadata.json")
    if (output.exists() or manifest_path.exists()) and not force:
        raise FileExistsError(
            f"Refusing to overwrite an existing acquisition: {output}. "
            "Use --force only if replacing this generated sample is intended."
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False)
    manifest_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    LOGGER.info("Saved %s source rows to %s", len(frame), output)
    LOGGER.info("Saved retrieval manifest to %s", manifest_path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows-per-quarter", type=int, default=DEFAULT_ROWS_PER_QUARTER)
    parser.add_argument("--open-rows", type=int, default=DEFAULT_OPEN_ROWS)
    parser.add_argument("--start-year", type=int, default=2020)
    parser.add_argument("--end-year", type=int, default=2024)
    parser.add_argument("--output", type=Path, default=RAW_DATA_DIR / "nyc_311_sample.csv")
    parser.add_argument("--force", action="store_true", help="Replace the generated sample.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    frame, metadata = acquire_sample(
        rows_per_quarter=args.rows_per_quarter,
        open_rows=args.open_rows,
        start_year=args.start_year,
        end_year=args.end_year,
    )
    save_sample(frame, metadata, args.output, force=args.force)


if __name__ == "__main__":
    main()
