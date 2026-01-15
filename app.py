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
    """
    Safely find a column in df that matches any keyword.
    Returns column name or None.
    """
    for col in df.columns:
        col_norm = col.lower().replace(" ", "").replace("_", "")
        for key in keywords:
            key_norm = key.lower().replace(" ", "").replace("_", "")
            if key_norm in col_norm:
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

def get_filtered_insight_df():
    if selected_data_type == "Enrolment":
        df = enrolment_cleaned_df.copy()
    elif selected_data_type == "Demographic":
        df = demographic_cleaned_df.copy()
    else:
        df = biometric_cleaned_df.copy()

    if selected_state != "All":
        df = df[df[state_col] == selected_state]

    if selected_district != "All":
        df = df[df[district_col] == selected_district]

    if selected_pincode != "All":
        df = df[df[pincode_col].astype(str) == selected_pincode]

    return df


# ---- LOAD DATA ----
enrolment_cleaned_df, demographic_cleaned_df, biometric_cleaned_df = load_cleaned_data()
enrolment_forecast_df, demographic_forecast_df, biometric_forecast_df = load_forecast_data()
state_geojson, district_geojson = load_geojson()

# -------------------------
# COLUMN DETECTION (GLOBAL)
# -------------------------
state_col = find_column(enrolment_cleaned_df, ["state", "st"])
district_col = find_column(enrolment_cleaned_df, ["district", "dist"])
pincode_col = find_column(enrolment_cleaned_df, ["pincode", "pin"])

if not all([state_col, district_col, pincode_col]):
    st.error("Required columns (state/district/pincode) not found in CSV")
    st.stop()

# --------------------------------------------------
# LOAD ANOMALY DATA (FROM ZIP FILES)
# --------------------------------------------------
@st.cache_data(show_spinner=False)
def load_anomaly_data():
    return (
        pd.read_csv("data\\anomaly data\\enrolment_anomalies_scored.csv"),
        pd.read_csv("data\\anomaly data\\demographic_anomalies_scored.csv"),
        pd.read_csv("data\\anomaly data\\biometric_anomalies_scored.csv")
    )

enrolment_anomaly_df, demographic_anomaly_df, biometric_anomaly_df = load_anomaly_data()

# --------------------------------------------------
# COMBINE ANOMALY DATA & COUNT USING Z-SCORE
# --------------------------------------------------
anomaly_combined_df = pd.concat(
    [enrolment_anomaly_df, demographic_anomaly_df, biometric_anomaly_df],
    ignore_index=True
)

numeric_cols = anomaly_combined_df.select_dtypes(include="number").columns

# Remove columns with zero variance
numeric_cols = [
    c for c in numeric_cols
    if anomaly_combined_df[c].std() not in (0, None)
]

z_scores = (
    (anomaly_combined_df[numeric_cols] - anomaly_combined_df[numeric_cols].mean())
    / anomaly_combined_df[numeric_cols].std()
).abs()

anomaly_count = (z_scores > 3).any(axis=1).sum()

# --------------------------------------------------
PINCODE_COL = find_column(enrolment_cleaned_df, ["pincode", "pin"])

if PINCODE_COL:
    active_aadhaar_centres = (
        enrolment_cleaned_df[PINCODE_COL]
        .astype(str)
        .str.strip()
        .replace("", pd.NA)
        .dropna()
        .nunique()
    )
else:
    active_aadhaar_centres = "N/A"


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

k1, k2, k3, k4, k5, k6, k7 = st.columns(7)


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

# Active Aadhaar Centres
k6.metric(
    "Active Aadhaar Centres",
    f"{active_aadhaar_centres:,}" if active_aadhaar_centres != "N/A" else "N/A"
)
k7.metric("Detected Anomalies", anomaly_count)
 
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

    # -------------------------
    # MAP LEVEL CONTROL
    # -------------------------
    map_level = st.selectbox(
        "Map Level",
        ["State Level", "District Level"],
        key="map_level"
    )

    # -------------------------
    # MAP CONFIG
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
    # COPY DATA
    # -------------------------
    enrol_df = enrolment_cleaned_df.copy()
    demo_df  = demographic_cleaned_df.copy()
    bio_df   = biometric_cleaned_df.copy()

    for df in [enrol_df, demo_df, bio_df]:
        df[location_col] = df[location_col].apply(normalize_region_name)

    # -------------------------
    # ENROLMENT METRICS
    # -------------------------
    enrol_cols = [c for c in enrol_df.columns if "age" in c.lower()]
    enrol_df["Enrolment Updates"] = enrol_df[enrol_cols].sum(axis=1)

    # -------------------------
    # DEMOGRAPHIC METRICS
    # -------------------------
    demo_cols = [c for c in demo_df.columns if "demo" in c.lower()]
    demo_df["Demographic Updates"] = demo_df[demo_cols].sum(axis=1)

    # -------------------------
    # BIOMETRIC METRICS
    # -------------------------
    bio_cols = [c for c in bio_df.columns if "bio" in c.lower()]
    bio_df["Biometric Updates"] = bio_df[bio_cols].sum(axis=1)

    # -------------------------
    # AGGREGATE
    # -------------------------
    enrol_agg = (
        enrol_df
        .groupby(location_col, as_index=False)
        .agg({
            "Enrolment Updates": "sum",
            pincode_col: "nunique"
        })
        .rename(columns={pincode_col: "Active Aadhaar Centres"})
    )

    demo_agg = (
        demo_df
        .groupby(location_col, as_index=False)["Demographic Updates"]
        .sum()
    )

    bio_agg = (
        bio_df
        .groupby(location_col, as_index=False)["Biometric Updates"]
        .sum()
    )

    # -------------------------
    # MERGE ALL
    # -------------------------
    df_map = (
        enrol_agg
        .merge(demo_agg, on=location_col, how="left")
        .merge(bio_agg, on=location_col, how="left")
        .fillna(0)
    )

    df_map["Total Load"] = (
        df_map["Enrolment Updates"]
        + df_map["Demographic Updates"]
        + df_map["Biometric Updates"]
    )

    # -------------------------
    # CHOROPLETH MAP (TOTAL LOAD)
    # -------------------------
    fig_map = px.choropleth(
        df_map,
        geojson=geojson,
        locations=location_col,
        featureidkey=feature_key,
        color="Total Load",
        color_continuous_scale="YlOrRd",
        hover_name=location_col,
        hover_data={
            "Enrolment Updates": ":,",
            "Demographic Updates": ":,",
            "Biometric Updates": ":,",
            "Active Aadhaar Centres": ":,",
            "Total Load": ":,",
            location_col: False
        },
        title=f"Total Aadhaar Activity Load ({map_level})"
    )

    fig_map.update_geos(
        fitbounds="locations",
        visible=False,
        projection_scale=5.2,
        center={"lat": 22.5, "lon": 79}
    )

    fig_map.update_layout(
        height=420,
        margin=dict(l=0, r=0, t=40, b=0)
    )

    st.plotly_chart(
        fig_map,
        use_container_width=True,
        config={"displayModeBar": False}
    )

    st.caption(
        "Hover to view enrolment, demographic, biometric updates and active Aadhaar centres."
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

st.divider()
# ==================================================
# OVERALL DASHBOARD ENDS HERE
# ==================================================

# --------------------------------------------------
# SAFETY CHECK (MANDATORY)
# --------------------------------------------------
if not all([state_col, district_col, pincode_col]):
    st.error("Required columns (state, district, pincode) not found in data.")
    st.stop()

# --------------------------------------------------
# SIDEBAR FILTERS (FOR DETAILED INSIGHTS ONLY)
# --------------------------------------------------
st.sidebar.header("Detailed Insights Filters")

# ---- STATE FILTER ----
all_states = sorted(enrolment_cleaned_df[state_col].dropna().unique())
selected_state = st.sidebar.selectbox(
    "Select State",
    ["All"] + all_states
)

# ---- DISTRICT FILTER (CASCADING) ----
district_df = (
    enrolment_cleaned_df
    if selected_state == "All"
    else enrolment_cleaned_df[enrolment_cleaned_df[state_col] == selected_state]
)

all_districts = sorted(district_df[district_col].dropna().unique())
selected_district = st.sidebar.selectbox(
    "Select District",
    ["All"] + all_districts
)

# ---- PINCODE FILTER (CASCADING) ----
pincode_df = (
    district_df
    if selected_district == "All"
    else district_df[district_df[district_col] == selected_district]
)

all_pincodes = sorted(pincode_df[pincode_col].astype(str).unique())
selected_pincode = st.sidebar.selectbox(
    "Select Pincode",
    ["All"] + all_pincodes
)

# ---- DATA TYPE ----
selected_data_type = st.sidebar.radio(
    "Select Data Type",
    ["Enrolment", "Demographic", "Biometric"]
)

# --------------------------------------------------
# FILTERED INSIGHT DATAFRAME (SINGLE SOURCE OF TRUTH)
# --------------------------------------------------
insight_df = get_filtered_insight_df(
    # enrolment_cleaned_df,
    # demographic_cleaned_df,
    # biometric_cleaned_df,
    # selected_data_type,
    # state_col,
    # district_col,
    # pincode_col,
    # selected_state,
    # selected_district,
    # selected_pincode
)# ==================================================
# POTENTIAL ANOMALIES + INSIGHTS
# ==================================================
stress_left, stress_right = st.columns([1.3, 1])

# ==================================================
# LEFT COLUMN
# ==================================================
with stress_left:

    # -------------------------
    # POTENTIAL ANOMALIES
    # -------------------------
    st.subheader("Potential Anomalies")

    anomaly_df = insight_df.copy()

    if selected_state == "All":
        group_col = state_col
        level_label = "State"
    elif selected_district == "All":
        group_col = district_col
        level_label = "District"
    else:
        group_col = pincode_col
        level_label = "Centre"

    if selected_data_type == "Enrolment":
        metric_cols = [c for c in anomaly_df.columns if "age" in c.lower()]
    elif selected_data_type == "Demographic":
        metric_cols = [c for c in anomaly_df.columns if "demo" in c.lower()]
    else:
        metric_cols = [c for c in anomaly_df.columns if "bio" in c.lower()]

    display_df = pd.DataFrame()

    if metric_cols:
        agg_df = anomaly_df.groupby(group_col, as_index=False)[metric_cols].sum()
        agg_df["Total Load"] = agg_df[metric_cols].sum(axis=1)

        mean_val = agg_df["Total Load"].mean()
        std_val = agg_df["Total Load"].std()

        agg_df["z_score"] = (agg_df["Total Load"] - mean_val) / std_val
        agg_df["Change (%)"] = (agg_df["z_score"] * 100).round(1)

        anomalies = (
            agg_df
            .assign(abs_z=agg_df["z_score"].abs())
            .sort_values("abs_z", ascending=False)
            .head(5)
        )

        anomalies["Status"] = "Flagged"
        anomalies["Change (%)"] = anomalies["Change (%)"].apply(
            lambda x: f"↑ {abs(x)}%" if x >= 0 else f"↓ {abs(x)}%"
        )

        anomalies.rename(columns={group_col: level_label}, inplace=True)
        display_df = anomalies[[level_label, "Change (%)", "Status"]]

        st.dataframe(
            display_df,
            use_container_width=True,
            height=240,
            hide_index=True
        )

    # -------------------------
    # ACTION RECOMMENDATIONS
    # -------------------------
    if not display_df.empty:

        affected = display_df[level_label].tolist()
        recommendations = []

        if selected_data_type == "Biometric":
            recommendations += [
                f"Deploy additional biometric kits in high-stress {level_label.lower()}s such as **{affected[0]}**.",
                "Conduct biometric device audits in flagged regions."
            ]
        elif selected_data_type == "Demographic":
            recommendations += [
                f"Initiate focused demographic correction drives in regions like **{affected[0]}**.",
                "Strengthen document validation workflows."
            ]
        else:
            recommendations += [
                f"Plan targeted enrolment camps in high-growth centres such as **{affected[0]}**.",
                "Reallocate staff capacity to handle enrolment surges."
            ]

        recommendations += [
            f"Prioritise monitoring of the top {len(affected)} flagged regions.",
            "Review anomaly trends monthly to prevent sustained overload."
        ]

        st.markdown("""
        <div style="
            background:#f8fafc;
            border:1px solid #e5e7eb;
            border-radius:12px;
            padding:18px;
            margin-top:16px;">
            <h4>Action Recommendations</h4>
            <ul>
        """ + "".join([f"<li>{r}</li>" for r in recommendations]) + """
            </ul>
            <small>Top 5 regions by abnormal deviation | Data Type: """ + selected_data_type + """</small>
        </div>
        """, unsafe_allow_html=True)

# ==================================================
# RIGHT COLUMN
# ==================================================
with stress_right:

    # -------------------------
    # UPDATE DISTRIBUTION
    # -------------------------
    st.subheader("Update Distribution")

    def sum_updates(df, key):
        cols = [c for c in df.columns if key in c.lower()]
        return df[cols].sum().sum() if cols else 0

    donut_data = pd.DataFrame({
        "Type": ["Enrolment", "Demographic", "Biometric"],
        "Value": [
            sum_updates(enrolment_cleaned_df, "age"),
            sum_updates(demographic_cleaned_df, "demo"),
            sum_updates(biometric_cleaned_df, "bio")
        ]
    }).query("Value > 0")

    fig = px.pie(
        donut_data,
        names="Type",
        values="Value",
        hole=0.55,
        color="Type",
        color_discrete_map={
            "Enrolment": "#f1c40f",
            "Demographic": "#e67e22",
            "Biometric": "#c0392b"
        }
    )

    fig.update_traces(textinfo="percent+label")
    fig.update_layout(height=260, margin=dict(t=40, b=10))
    st.plotly_chart(fig, use_container_width=True)

    # -------------------------
    # STRESS SEVERITY
    # -------------------------
    st.subheader("Stress Severity Distribution")

    severity = agg_df.copy()
    severity["Severity"] = severity["z_score"].apply(
        lambda z: "Critical" if z >= 3 else "High" if z >= 2 else "Moderate" if z >= 1.5 else None
    )

    sev_counts = severity.dropna(subset=["Severity"]).groupby("Severity").size().reset_index(name="Count")

    if not sev_counts.empty:
        fig2 = px.pie(
            sev_counts,
            names="Severity",
            values="Count",
            hole=0.55,
            color="Severity",
            color_discrete_map={
                "Critical": "#c0392b",
                "High": "#e67e22",
                "Moderate": "#f1c40f"
            }
        )
        fig2.update_traces(textinfo="percent+label")
        fig2.update_layout(height=260, margin=dict(t=40, b=10))
        st.plotly_chart(fig2, use_container_width=True)

st.caption("Data Sources: Cleaned Aadhaar Data & ML Forecasts (2026)")

st.divider()
# ==================================================
# DAILY AGE-GROUP TREND ANALYSIS
# ==================================================

st.subheader("Daily Update Trend by Age Groups")

# -------------------------
# SELECT DATASET BASED ON SIDEBAR
# -------------------------
if selected_data_type == "Enrolment":
    trend_df = enrolment_cleaned_df.copy()
    age_keywords = ["age"]
elif selected_data_type == "Demographic":
    trend_df = demographic_cleaned_df.copy()
    age_keywords = ["demo"]
else:
    trend_df = biometric_cleaned_df.copy()
    age_keywords = ["bio"]

# -------------------------
# APPLY SIDEBAR GEO FILTERS
# -------------------------
if selected_state != "All":
    trend_df = trend_df[trend_df[state_col] == selected_state]

if selected_district != "All":
    trend_df = trend_df[trend_df[district_col] == selected_district]

if selected_pincode != "All":
    trend_df = trend_df[
        trend_df[pincode_col].astype(str) == str(selected_pincode)
    ]

# -------------------------
# DATE COLUMN DETECTION
# -------------------------
date_col = find_column(trend_df, ["date", "day", "time"])

if not date_col:
    st.info("Date column not found for daily trend analysis.")
else:
    # ✅ Robust date parsing (Indian + mixed formats)
    trend_df[date_col] = pd.to_datetime(
        trend_df[date_col],
        dayfirst=True,
        errors="coerce"
    )

    # Drop invalid dates
    trend_df = trend_df.dropna(subset=[date_col])

    # -------------------------
    # AGE GROUP COLUMNS
    # -------------------------
    age_cols = [
        c for c in trend_df.columns
        if any(k in c.lower() for k in age_keywords)
    ]

    if not age_cols:
        st.info("No age-group data available for selected filters.")
    else:
        # -------------------------
        # AGGREGATE DAILY
        # -------------------------
        daily_trend = (
            trend_df
            .groupby(date_col)[age_cols]
            .sum()
            .reset_index()
            .sort_values(date_col)
        )

        # -------------------------
        # MELT FOR MULTI-LINE PLOT
        # -------------------------
        daily_trend_melted = daily_trend.melt(
            id_vars=date_col,
            value_vars=age_cols,
            var_name="Age Group",
            value_name="Total Updates"
        )

        # -------------------------
        # RED–ORANGE–YELLOW COLOR SCHEME
        # -------------------------
        age_color_map = {}

        for col in age_cols:
            col_lower = col.lower()
            if "18" in col_lower or "greater" in col_lower:
                age_color_map[col] = "#C0392B"   # 🔴 Red
            elif "5_17" in col_lower or "6_17" in col_lower:
                age_color_map[col] = "#E67E22"   # 🟠 Orange
            else:
                age_color_map[col] = "#F1C40F"   # 🟡 Yellow

        # -------------------------
        # LINE CHART
        # -------------------------
        fig_daily_trend = px.line(
            daily_trend_melted,
            x=date_col,
            y="Total Updates",
            color="Age Group",
            markers=True,
            color_discrete_map=age_color_map,
            title=f"Daily {selected_data_type} Trend by Age Groups"
        )

        fig_daily_trend.update_traces(
            line=dict(width=2.5),
            marker=dict(size=6)
        )

        fig_daily_trend.update_layout(
            height=420,
            xaxis_title="Date",
            yaxis_title="Number of Updates",
            legend_title="Age Groups",
            margin=dict(l=20, r=20, t=60, b=20)
        )

        st.plotly_chart(
            fig_daily_trend,
            use_container_width=True,
            config={"displayModeBar": False}
        )

        st.caption(
            f"Daily trend segmented by age groups | Data Type: {selected_data_type}"
        )
