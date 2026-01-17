# Central configuration for paths, constants, and UI styles

# Page title and layout
PAGE_TITLE = "Aadhaar Lifecycle Analytics & Planning Dashboard"
PAGE_LAYOUT = "wide"

# Data file paths
CLEANED_ENROLMENT_PATH = "data/cleaned data/enrolment_cleaned.csv"
CLEANED_DEMOGRAPHIC_PATH = "data/cleaned data/demographic_cleaned.csv"
CLEANED_BIOMETRIC_PATH = "data/cleaned data/biometric_cleaned.csv"

FORECAST_ENROLMENT_PATH = "data/ml predictions/state_wise_enrolment_forecast_2026.csv"
FORECAST_DEMOGRAPHIC_PATH = "data/ml predictions/state_wise_demographic_forecast_2026.csv"
FORECAST_BIOMETRIC_PATH = "data/ml predictions/state_wise_biometric_forecast_2026.csv"

ANOMALY_ENROLMENT_PATH = "data/anomaly data/enrolment_anomalies_scored.csv"
ANOMALY_DEMOGRAPHIC_PATH = "data/anomaly data/demographic_anomalies_scored.csv"
ANOMALY_BIOMETRIC_PATH = "data/anomaly data/biometric_anomalies_scored.csv"

# GeoJSON paths and keys
STATE_GEOJSON_PATH = "map/states/india_state.geojson"
DISTRICT_GEOJSON_PATH = "map/districts/india_districts.geojson"
STATE_GEO_KEY = "st_nm"
DISTRICT_GEO_KEY = "district"

# Shared UI styles
STYLE_BASE = """
<style>
.block-container {
    padding-top: 1rem;
    padding-bottom: 2rem;
    max-height: none;
    overflow-y: auto;
}
</style>
"""

STYLE_DF_DARK_SUPPORT = """
<style>
    div[data-testid="stDataFrame"] { color: inherit; }
</style>
"""

# Color theme constants
COLOR_ENROLMENT = "#f1c40f"
COLOR_DEMOGRAPHIC = "#e67e22"
COLOR_BIOMETRIC = "#c0392b"
