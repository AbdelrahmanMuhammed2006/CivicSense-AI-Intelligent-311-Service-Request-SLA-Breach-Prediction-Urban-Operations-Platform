# Data Provenance and Modeling Methodology

## Source

- **Title:** 311 Service Requests from 2020 to Present
- **Publisher:** NYC Open Data / City of New York
- **Landing page:** https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9
- **Socrata API:** https://data.cityofnewyork.us/resource/erm2-nwe9.json
- **Metadata API:** https://data.cityofnewyork.us/api/views/erm2-nwe9.json
- **Dataset ID:** `erm2-nwe9`
- **Access date:** 2026-12-12
- **Attribution in metadata:** `311`
- **License metadata:** The Socrata metadata API returned no explicit `licenseId` or rights statement. Review the [NYC Open Data Terms of Use](https://opendata.cityofnewyork.us/overview/nyc-open-data-terms-of-use/) and dataset landing-page terms before redistribution. This project downloads a selected-field sample for local academic analysis and does not redistribute the full source data.

## Metadata inspection

The metadata title is “311 Service Requests from 2020 to Present.” Official field descriptions include `created_date` (“Date SR was created”), `closed_date` (“Date SR was closed by responding agency”), `due_date` (“Date when responding agency is expected to update the SR,” based on complaint type and internal SLAs), `agency`, `complaint_type`, `descriptor`, `borough`, coordinates, and other fields. The dataset is continuously updated and huge; counts and fields can change over time. On 2026-12-12, a live count query returned 3,457,597 records created during calendar year 2024, across resolved and unresolved records. Retrieval timestamp, query window, row count, and selected columns are recorded with each local acquisition.

The source metadata does not establish that `due_date` is a required resolution date. It is therefore excluded from features and is not treated as an official resolution deadline.

## Retrieval and sample design

The ingestion script uses the official API, selects only required columns, filters to explicit quarter windows, and caps returned rows. Its default sample takes the latest creation timestamps in each quarter for 2020–2024 and adds a separately capped trailing-30-day slice of currently open records. This deterministic, end-of-quarter sample gives temporal coverage but is not a random sample. The raw response is saved locally without modifying or replacing source records. The sample design and retrieval parameters are recorded in a sidecar manifest.

The recorded acquisition contains 53,000 rows, zero duplicate request IDs, 49,623 valid resolved outcomes, and 3,377 currently open records with unknown outcomes. There are 189 distinct complaint types and 18 agencies. These counts describe the local retrieved sample, not the full or current population of NYC 311 requests.

## Population and target

The target population is historical requests with a valid creation timestamp and a valid closure timestamp. Requests without a closure timestamp are right-censored; they are not labeled as non-breaches and are excluded from supervised target construction. The label is a **research benchmark**: resolution duration greater than 30 calendar days is positive; duration at or below 30 days is negative. It is not an official city SLA.

Invalid timestamps, negative durations, duplicate request identifiers, and missing required fields are assessed and reported. Date differences are elapsed calendar time; the project does not adjust for business days or holidays. The choice of 30 days is a transparent project convention, not a claim about city policy.

## Prediction-time feature contract

The simulated prediction moment is request creation. Candidate features are creation-time calendar parts, agency, complaint type, borough, location type, and submission channel. Request IDs and precise address are not model features. `closed_date`, `due_date`, `status`, resolution/update fields, and all outcome-derived values are forbidden from X. Geographic coordinates may be retained for maps but are excluded from the initial model unless availability and privacy are separately justified.

Preprocessing is fitted inside the training pipeline only. Categories are encoded with unknown-value handling. Splits are chronological; exact creation timestamps are kept together so simultaneous records cannot cross train, validation, or test boundaries. Training-only time-series CV also splits unique timestamps before mapping folds back to records. Validation informs selection/tuning, and the final test period is held out.

In the recorded run, training/development rows cover 2020-03-31 through 2024-03-31 and the held-out test period covers 2024-03-31 through 2024-12-31. The test contains 7,443 resolved requests. Exact timestamp cutoffs are stored in `models/metadata/model_metadata.json`.

## Interpretation and limitations

The model estimates association with the project's 30-day benchmark among the sampled resolved historical requests. It does not certify official SLA breaches, estimate causality, or determine how an agency should act. Scores are not called calibrated probabilities unless calibration is assessed. Recommendations are for human investigation, and subgroup performance and sample-selection effects must be reported.
