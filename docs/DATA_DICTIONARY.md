# NYC 311 Dataset Field Inventory

Source: official metadata API for dataset `erm2-nwe9`, inspected 2026-12-12. Metadata lists 47 fields; the project acquisition deliberately selects 17 fields. Exact labels and types are from the source catalog. Fields not acquired by CivicSense are shown for catalog context only.

| API field | NYC Open Data type | Project use |
|---|---|---|
| `unique_key` | text | Request identity for joins/display; never a model feature |
| `created_date` | calendar_date | Prediction-time source and chronological split |
| `closed_date` | calendar_date | Outcome eligibility and duration only; never a model feature |
| `agency` | text | Prediction-time categorical input |
| `agency_name` | text | Acquired for provenance/context; excluded from model |
| `complaint_type` | text | Prediction-time problem category |
| `descriptor` | text | Catalog field; not selected in current sample |
| `descriptor_2` | text | Catalog field; not selected |
| `location_type` | text | Prediction-time categorical input |
| `incident_zip` | text | Catalog field; not selected |
| `incident_address` | text | Not selected; avoid precise address features |
| `street_name` | text | Not selected |
| `cross_street_1` | text | Not selected |
| `cross_street_2` | text | Not selected |
| `intersection_street_1` | text | Not selected |
| `intersection_street_2` | text | Not selected |
| `address_type` | text | Not selected |
| `city` | text | Not selected |
| `landmark` | text | Not selected |
| `facility_type` | text | Not selected |
| `status` | text | Acquired for case context; excluded as outcome/post-intake leakage risk |
| `due_date` | calendar_date | Acquired for data quality only; official metadata says expected update date |
| `resolution_description` | text | Acquired for context only; excluded as post-outcome leakage |
| `resolution_action_updated_date` | calendar_date | Acquired for context only; excluded as post-intake information |
| `community_board` | text | Not selected |
| `council_district` | text | Not selected |
| `police_precinct` | text | Not selected |
| `bbl` | text | Not selected; parcel identifier |
| `borough` | text | Prediction-time categorical input |
| `x_coordinate_state_plane` | number | Not selected |
| `y_coordinate_state_plane` | number | Not selected |
| `open_data_channel_type` | text | Prediction-time categorical input |
| `park_facility_name` | text | Not selected |
| `park_borough` | text | Not selected |
| `vehicle_type` | text | Not selected |
| `taxi_company_borough` | text | Not selected |
| `taxi_pick_up_location` | text | Not selected |
| `bridge_highway_name` | text | Not selected |
| `bridge_highway_direction` | text | Not selected |
| `road_ramp` | text | Not selected |
| `bridge_highway_segment` | text | Not selected |
| `latitude` | number | Acquired for NYC map only; excluded from model; rounded for display |
| `longitude` | number | Acquired for NYC map only; excluded from model; rounded for display |
| `location` | point | Not selected; coordinates are selected instead |
| `:@computed_region_f5dn_yrer` | number | Not selected; source-generated community-district region |
| `:@computed_region_yeji_bk3q` | number | Not selected; source-generated borough-boundary region |
| `:@computed_region_sbqj_enih` | number | Not selected; source-generated police-precinct region |
| `:@computed_region_92fq_4b7q` | number | Not selected; source-generated council-district region |

## Selected-field rationale

The local sample contains: request key, created/closed/due dates, agency name and code, complaint type, descriptor, location type, ZIP, borough, status, resolution description/update date, intake channel, and latitude/longitude. The model uses only creation-time calendar parts, agency code, complaint type, borough, location type, and intake channel. IDs, precise location, postal code, agency display name, descriptors, due/closed dates, status, and resolution text are excluded from model inputs.
