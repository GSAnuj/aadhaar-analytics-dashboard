import streamlit as st
import pandas as pd
import plotly.express as px
import json

# --------------------------------------------------
# FORCE SCROLLING
# --------------------------------------------------
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1rem;
        padding-bottom: 2rem;
        max-height: none;
        overflow-y: auto;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------
st.set_page_config(
    page_title="Aadhaar Lifecycle Analytics & Planning Dashboard",
    layout="wide"
)

st.title("Aadhaar Lifecycle Analytics & Planning Dashboard")

# --------------------------------------------------
# LOAD DATA (CACHED)
# --------------------------------------------------
@st.cache_data(show_spinner=False)
def load_cleaned_data():
    return (
        pd.read_csv("data/cleaned data/enrolment_cleaned.csv"),
        pd.read_csv("data/cleaned data/demographic_cleaned.csv"),
        pd.read_csv("data/cleaned data/biometric_cleaned.csv")
    )

@st.cache_data(show_spinner=False)
def load_forecast_data():
    return (
        pd.read_csv("data/ml predictions/state_wise_enrolment_forecast_2026.csv"),
        pd.read_csv("data/ml predictions/state_wise_demographic_forecast_2026.csv"),
        pd.read_csv("data/ml predictions/state_wise_biometric_forecast_2026.csv")
    )

@st.cache_resource(show_spinner=False)
def load_geojson():
    with open("map/states/india_state.geojson", "r") as f:
        state_geojson = json.load(f)
    with open("map/districts/india_districts.geojson", "r") as f:
        district_geojson = json.load(f)
    return state_geojson, district_geojson
# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------
def find_column(df, keywords):
    for col in df.columns:
        for key in keywords:
            if key.lower() in col.lower():
                return col
    return None


def total_numeric_sum(df):
    return int(df.select_dtypes(include="number").sum().sum())


def get_numeric_column(df):
    return df.select_dtypes(include="number").columns[0]

def find_geojson_key(geojson, keywords):
    """
    Auto-detect the property key in GeoJSON that matches given keywords
    """
    sample_props = geojson["features"][0]["properties"].keys()
    for key in sample_props:
        for kw in keywords:
            if kw.lower() in key.lower():
                return key
    return None

# ---- LOAD DATA ----
enrolment_cleaned_df, demographic_cleaned_df, biometric_cleaned_df = load_cleaned_data()
enrolment_forecast_df, demographic_forecast_df, biometric_forecast_df = load_forecast_data()
state_geojson, district_geojson = load_geojson()

# --------------------------------------------------
# GEOJSON PROPERTY KEYS (CONFIRMED)
# --------------------------------------------------
STATE_GEO_KEY = "st_nm"      # state name in district geojson
DISTRICT_GEO_KEY = "district"





# 🔥 NORMALIZATION (CRITICAL FIX)
def normalize_region_name(name):
    if pd.isna(name):
        return name
    name = str(name).upper().strip()
    replacements = {
        "NCT OF DELHI": "DELHI",
        "ORISSA": "ODISHA",
        "JAMMU & KASHMIR": "JAMMU AND KASHMIR",
        "DADRA & NAGAR HAVELI": "DADRA AND NAGAR HAVELI",
        "DAMAN & DIU": "DAMAN AND DIU"
    }
    return replacements.get(name, name)


# --------------------------------------------------
# AUTO-DETECT COLUMNS
# --------------------------------------------------
STATE_COL = find_column(enrolment_cleaned_df, ["state"])
DISTRICT_COL = find_column(biometric_cleaned_df, ["district"])
MONTH_COL = find_column(enrolment_forecast_df, ["month", "date"])


# --------------------------------------------------
# NORMALIZE GEOJSON (SAFE & CORRECT)
# --------------------------------------------------
for feature in state_geojson["features"]:
    props = feature.get("properties", {})
    if STATE_GEO_KEY in props:
        props[STATE_GEO_KEY] = normalize_region_name(props[STATE_GEO_KEY])


for feature in district_geojson["features"]:
    props = feature.get("properties", {})
    if DISTRICT_GEO_KEY in props:
        props[DISTRICT_GEO_KEY] = normalize_region_name(props[DISTRICT_GEO_KEY])

# --------------------------------------------------
# KPI SECTION (DATA-CORRECT)
# --------------------------------------------------

def compute_total(df, keywords):
    metric_cols = [
        c for c in df.columns
        if any(k in c.lower() for k in keywords)
    ]
    return int(df[metric_cols].sum().sum())

k1, k2, k3, k4, k5 = st.columns(5)

# Total Enrolments
k1.metric(
    "Total Enrolments",
    f"{compute_total(enrolment_cleaned_df, ['age']):,}"
)

# Demographic Updates
k2.metric(
    "Demographic Updates",
    f"{compute_total(demographic_cleaned_df, ['demo']):,}"
)

# Biometric Updates
k3.metric(
    "Biometric Updates",
    f"{compute_total(biometric_cleaned_df, ['bio']):,}"
)

# Active States
k4.metric(
    "Active States",
    enrolment_cleaned_df[STATE_COL].nunique()
)

# Active Districts
k5.metric(
    "Active Districts",
    biometric_cleaned_df[DISTRICT_COL].nunique()
)

st.divider()

# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------
st.session_state.setdefault("map_level", "State Level")
st.session_state.setdefault("map_data_type", "Enrolment")

# --------------------------------------------------
# LAYOUT
# --------------------------------------------------
left, right = st.columns([1.3, 1])

# =========================
# MAP SECTION (LEFT COLUMN)
# =========================
with left:
    st.subheader("Regional Aadhaar Activity Load")

    # Map Level → DROPDOWN
    map_level = st.selectbox(
        "Map Level",
        ["State Level", "District Level"],
        key="map_level"
    )

    # Data Type → RADIO
    map_data_type = st.radio(
        "Select Data Type",
        ["Enrolment", "Demographic", "Biometric"],
        horizontal=True,
        key="map_data_type"
    )


    # -------------------------
    # SELECT DATASET
    # -------------------------
    if map_data_type == "Enrolment":
        df_map = enrolment_cleaned_df.copy()
    elif map_data_type == "Demographic":
        df_map = demographic_cleaned_df.copy()
    else:
        df_map = biometric_cleaned_df.copy()

    # -------------------------
    # MAP LEVEL CONFIG
    # -------------------------
    if map_level == "State Level":
        geojson = state_geojson
        location_col = STATE_COL
        feature_key = "properties.st_nm"
    else:
        geojson = district_geojson
        location_col = DISTRICT_COL
        feature_key = "properties.district"

    # -------------------------
    # METRIC LOGIC (COLUMN-SAFE)
    # -------------------------
    df_map[location_col] = df_map[location_col].apply(normalize_region_name)

    def find_metric_cols(df, keywords):
        return [c for c in df.columns if any(k in c.lower() for k in keywords)]

    if map_data_type == "Enrolment":
        metric_cols = find_metric_cols(df_map, ["age"])
    elif map_data_type == "Biometric":
        metric_cols = find_metric_cols(df_map, ["bio"])
    else:
        metric_cols = find_metric_cols(df_map, ["demo"])

    if not metric_cols:
        st.error("No metric columns found for selected data type")
        st.stop()

    df_map["total_load"] = df_map[metric_cols].sum(axis=1)

    df_map = (
        df_map
        .groupby(location_col, as_index=False)["total_load"]
        .sum()
    )

    # -------------------------
    # CHOROPLETH MAP (SMALL)
    # -------------------------
    fig_map = px.choropleth(
        df_map,
        geojson=geojson,
        locations=location_col,
        featureidkey=feature_key,
        color="total_load",
        color_continuous_scale="YlOrRd",
        title=f"{map_data_type} Load ({map_level})"
    )

    fig_map.update_geos(
        fitbounds="locations",
        visible=False,
        projection_scale=5.2,
        center={"lat": 22.5, "lon": 79}
    )

    fig_map.update_layout(
        height=420,   # 👈 KEY: small enough to sit beside trend
        margin=dict(l=0, r=0, t=40, b=0)
    )

    st.plotly_chart(
        fig_map,
        use_container_width=True,
        config={"displayModeBar": False}
    )

# =========================
# TREND & FORECAST SECTION
# =========================
with right:
    st.subheader("Demand Trend & Forecast")

    # -------------------------
    # STATE DROPDOWN (TOP)
    # -------------------------
    state_col_forecast = find_column(enrolment_forecast_df, ["state"])

    selected_state = st.selectbox(
        "Select State",
        sorted(enrolment_forecast_df[state_col_forecast].unique())
    )

    # -------------------------
    # DATA TYPE RADIO
    # -------------------------
    trend_data_type = st.radio(
        "Select Data Type",
        ["Enrolment", "Demographic", "Biometric"],
        horizontal=True
    )

    # -------------------------
    # SELECT FORECAST DATA
    # -------------------------
    if trend_data_type == "Enrolment":
        trend_df = enrolment_forecast_df.copy()
    elif trend_data_type == "Demographic":
        trend_df = demographic_forecast_df.copy()
    else:
        trend_df = biometric_forecast_df.copy()

    # -------------------------
    # FILTER BY STATE
    # -------------------------
    trend_df = trend_df[trend_df[state_col_forecast] == selected_state]

    # -------------------------
    # AUTO-DETECT MONTH COLUMN
    # -------------------------
    def find_col(df, keywords):
        for c in df.columns:
            if any(k in c.lower() for k in keywords):
                return c
        return None

    month_col = find_col(trend_df, ["month", "date"])

    if not month_col:
        st.error("No Month/Date column found in forecast data")
        st.stop()

    # -------------------------
    # AUTO-DETECT PREDICTION COLUMNS
    # -------------------------
    prediction_cols = [
        c for c in trend_df.columns
        if "predicted" in c.lower()
    ]

    if not prediction_cols:
        st.error("No prediction columns found in forecast data")
        st.stop()

    # -------------------------
    # AGGREGATE DEMAND
    # -------------------------
    trend_df["Total_Predicted_Demand"] = trend_df[prediction_cols].sum(axis=1)

    trend_df = (
        trend_df
        .groupby(month_col, as_index=False)["Total_Predicted_Demand"]
        .sum()
    )

    # -------------------------
    # PLOT
    # -------------------------
    fig_trend = px.line(
        trend_df,
        x=month_col,
        y="Total_Predicted_Demand",
        markers=True,
        title=f"{trend_data_type} Demand Forecast (2026) — {selected_state}"
    )

    fig_trend.update_layout(
        height=420,
        margin=dict(l=0, r=0, t=40, b=0),
        xaxis_title="Month",
        yaxis_title="Predicted Demand"
    )

    st.plotly_chart(
        fig_trend,
        use_container_width=True,
        config={"displayModeBar": False}
    )



# --------------------------------------------------
# FOOTER
# --------------------------------------------------
st.divider()
st.caption("Data Sources: Cleaned Aadhaar Data & ML Forecasts (2026)")
