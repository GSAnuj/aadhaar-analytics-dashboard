import streamlit as st
import pandas as pd
import plotly.express as px
import json

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------
st.set_page_config(
    page_title="Aadhaar Lifecycle Analytics & Planning Dashboard",
    layout="wide"
)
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

st.title("Aadhaar Lifecycle Analytics & Planning Dashboard")

# --------------------------------------------------
# LOAD DATA (CACHED) - OPTIMIZATION #2: Cache raw data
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

@st.cache_data(show_spinner=False)
def load_anomaly_data():
    return (
        pd.read_csv("data\\anomaly data\\enrolment_anomalies_scored.csv"),
        pd.read_csv("data\\anomaly data\\demographic_anomalies_scored.csv"),
        pd.read_csv("data\\anomaly data\\biometric_anomalies_scored.csv")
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

def normalize_region_name(name):
    """Normalize region names for GeoJSON matching"""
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
# OPTIMIZATION #3: Cache GeoJSON normalization (ONCE)
# --------------------------------------------------
@st.cache_resource(show_spinner=False)
def normalize_geojson(geojson, key):
    """Normalize GeoJSON property names ONCE and cache"""
    for feature in geojson["features"]:
        props = feature.get("properties", {})
        if key in props:
            props[key] = normalize_region_name(props[key])
    return geojson

# ---- LOAD DATA ----
enrolment_cleaned_df, demographic_cleaned_df, biometric_cleaned_df = load_cleaned_data()
enrolment_forecast_df, demographic_forecast_df, biometric_forecast_df = load_forecast_data()
enrolment_anomaly_df, demographic_anomaly_df, biometric_anomaly_df = load_anomaly_data()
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

# Normalize GeoJSON ONCE using cache
STATE_GEO_KEY = "st_nm"
DISTRICT_GEO_KEY = "district"
state_geojson = normalize_geojson(state_geojson, STATE_GEO_KEY)
district_geojson = normalize_geojson(district_geojson, DISTRICT_GEO_KEY)

# -------------------------
# AUTO-DETECT FORECAST COLUMNS
# -------------------------
STATE_COL_FORECAST = find_column(enrolment_forecast_df, ["state"])
MONTH_COL = find_column(enrolment_forecast_df, ["month", "date"])

# ==================================================
# OPTIMIZATION #1 & #2: PRECOMPUTE GLOBAL DATA (NEVER DEPENDS ON SIDEBAR)
# ==================================================

# -------- GLOBAL: Anomaly Detection --------
@st.cache_data(show_spinner=False)
def compute_anomaly_count():
    """Compute anomaly count ONCE - doesn't depend on sidebar"""
    anomaly_combined_df = pd.concat(
        [enrolment_anomaly_df, demographic_anomaly_df, biometric_anomaly_df],
        ignore_index=True
    )
    numeric_cols = anomaly_combined_df.select_dtypes(include="number").columns
    numeric_cols = [
        c for c in numeric_cols
        if anomaly_combined_df[c].std() not in (0, None)
    ]
    z_scores = (
        (anomaly_combined_df[numeric_cols] - anomaly_combined_df[numeric_cols].mean())
        / anomaly_combined_df[numeric_cols].std()
    ).abs()
    return (z_scores > 3).any(axis=1).sum()

# -------- GLOBAL: Active Aadhaar Centres --------
@st.cache_data(show_spinner=False)
def compute_active_centres():
    """Compute active centres ONCE - doesn't depend on sidebar"""
    if pincode_col:
        return (
            enrolment_cleaned_df[pincode_col]
            .astype(str)
            .str.strip()
            .replace("", pd.NA)
            .dropna()
            .nunique()
        )
    return "N/A"

# -------- GLOBAL: KPI Computations --------
@st.cache_data(show_spinner=False)
def compute_kpis():
    """Compute all KPIs ONCE - doesn't depend on sidebar"""
    def compute_total(df, keywords):
        metric_cols = [
            c for c in df.columns
            if any(k in c.lower() for k in keywords)
        ]
        return int(df[metric_cols].sum().sum())
    
    uts = [
        "Andaman and Nicobar Islands", "Chandigarh",
        "Dadra and Nagar Haveli and Daman and Diu", "Lakshadweep",
        "Puducherry", "Ladakh", "Delhi", "Jammu and Kashmir"
    ]
    
    all_states = enrolment_cleaned_df[state_col].unique()
    active_uts = sum(1 for s in all_states if s in uts)
    active_states = len(all_states) - active_uts
    
    return {
        "total_enrolments": compute_total(enrolment_cleaned_df, ['age']),
        "demographic_updates": compute_total(demographic_cleaned_df, ['demo']),
        "biometric_updates": compute_total(biometric_cleaned_df, ['bio']),
        "active_states": active_states,
        "active_uts": active_uts,
        "active_districts": biometric_cleaned_df[district_col].nunique(),
    }

# -------- GLOBAL: State-Level Map Aggregation --------
@st.cache_data(show_spinner=False)
def compute_state_map_data():
    """Aggregate map data at STATE level ONCE - never changes with sidebar"""
    enrol_df = enrolment_cleaned_df.copy()
    demo_df = demographic_cleaned_df.copy()
    bio_df = biometric_cleaned_df.copy()
    
    # Normalize region names
    for df in [enrol_df, demo_df, bio_df]:
        df[state_col] = df[state_col].apply(normalize_region_name)
    
    # Compute metrics
    enrol_cols = [c for c in enrol_df.columns if "age" in c.lower()]
    enrol_df["Enrolment Updates"] = enrol_df[enrol_cols].sum(axis=1)
    
    demo_cols = [c for c in demo_df.columns if "demo" in c.lower()]
    demo_df["Demographic Updates"] = demo_df[demo_cols].sum(axis=1)
    
    bio_cols = [c for c in bio_df.columns if "bio" in c.lower()]
    bio_df["Biometric Updates"] = bio_df[bio_cols].sum(axis=1)
    
    # Aggregate by state
    enrol_agg = (
        enrol_df
        .groupby(state_col, as_index=False)
        .agg({
            "Enrolment Updates": "sum",
            pincode_col: "nunique"
        })
        .rename(columns={pincode_col: "Active Aadhaar Centres"})
    )
    
    demo_agg = (
        demo_df
        .groupby(state_col, as_index=False)["Demographic Updates"]
        .sum()
    )
    
    bio_agg = (
        bio_df
        .groupby(state_col, as_index=False)["Biometric Updates"]
        .sum()
    )
    
    # Merge
    df_map = (
        enrol_agg
        .merge(demo_agg, on=state_col, how="left")
        .merge(bio_agg, on=state_col, how="left")
        .fillna(0)
    )
    
    df_map["Total Load"] = (
        df_map["Enrolment Updates"]
        + df_map["Demographic Updates"]
        + df_map["Biometric Updates"]
    )
    
    return df_map

# -------- GLOBAL: District-Level Map Aggregation --------
@st.cache_data(show_spinner=False)
def compute_district_map_data():
    """Aggregate map data at DISTRICT level ONCE - never changes with sidebar"""
    enrol_df = enrolment_cleaned_df.copy()
    demo_df = demographic_cleaned_df.copy()
    bio_df = biometric_cleaned_df.copy()
    
    # Normalize region names
    for df in [enrol_df, demo_df, bio_df]:
        df[district_col] = df[district_col].apply(normalize_region_name)
    
    # Compute metrics
    enrol_cols = [c for c in enrol_df.columns if "age" in c.lower()]
    enrol_df["Enrolment Updates"] = enrol_df[enrol_cols].sum(axis=1)
    
    demo_cols = [c for c in demo_df.columns if "demo" in c.lower()]
    demo_df["Demographic Updates"] = demo_df[demo_cols].sum(axis=1)
    
    bio_cols = [c for c in bio_df.columns if "bio" in c.lower()]
    bio_df["Biometric Updates"] = bio_df[bio_cols].sum(axis=1)
    
    # Aggregate by district
    enrol_agg = (
        enrol_df
        .groupby(district_col, as_index=False)
        .agg({
            "Enrolment Updates": "sum",
            pincode_col: "nunique"
        })
        .rename(columns={pincode_col: "Active Aadhaar Centres"})
    )
    
    demo_agg = (
        demo_df
        .groupby(district_col, as_index=False)["Demographic Updates"]
        .sum()
    )
    
    bio_agg = (
        bio_df
        .groupby(district_col, as_index=False)["Biometric Updates"]
        .sum()
    )
    
    # Merge
    df_map = (
        enrol_agg
        .merge(demo_agg, on=district_col, how="left")
        .merge(bio_agg, on=district_col, how="left")
        .fillna(0)
    )
    
    df_map["Total Load"] = (
        df_map["Enrolment Updates"]
        + df_map["Demographic Updates"]
        + df_map["Biometric Updates"]
    )
    
    return df_map

# -------- GLOBAL: Forecast Aggregation (All States) --------
@st.cache_data(show_spinner=False)
def compute_all_forecast_data(data_type):
    """Pre-aggregate forecast data for all states - doesn't change with sidebar"""
    if data_type == "Enrolment":
        forecast_df = enrolment_forecast_df.copy()
    elif data_type == "Demographic":
        forecast_df = demographic_forecast_df.copy()
    else:
        forecast_df = biometric_forecast_df.copy()
    
    prediction_cols = [c for c in forecast_df.columns if "predicted" in c.lower()]
    
    if not prediction_cols:
        return None
    
    forecast_df["Total_Predicted_Demand"] = forecast_df[prediction_cols].sum(axis=1)
    
    return (
        forecast_df
        .groupby(STATE_COL_FORECAST, as_index=False)
        .apply(lambda x: x[[MONTH_COL, "Total_Predicted_Demand"]].drop_duplicates(MONTH_COL))
        .reset_index(drop=True)
    )


# --------------------------------------------------
# KPI SECTION - USING CACHED GLOBAL DATA
# --------------------------------------------------
kpis = compute_kpis()
anomaly_count = compute_anomaly_count()
active_centres = compute_active_centres()

k1, k2, k3, k4, k5, k6, k7 = st.columns(7)

k1.metric("Total Enrolments", f"{kpis['total_enrolments']:,}")
k2.metric("Demographic Updates", f"{kpis['demographic_updates']:,}")
k3.metric("Biometric Updates", f"{kpis['biometric_updates']:,}")
k4.metric("Active States & UTs", kpis['active_states'] + kpis['active_uts'])
k5.metric("Active Districts", kpis['active_districts'])
k6.metric("Active Aadhaar Centres", f"{active_centres:,}" if active_centres != "N/A" else "N/A")
k7.metric("Detected Anomalies", anomaly_count)
 
st.divider()

# ==================================================
# OPTIMIZATION #4: GLOBAL DASHBOARD (NO SIDEBAR DEPENDENCY)
# ==================================================

# --------------------------------------------------
# MAP SECTION - USING CACHED GLOBAL DATA (NOT FILTERED BY SIDEBAR)
# --------------------------------------------------
left, right = st.columns([1.3, 1])

with left:
    st.subheader("Regional Aadhaar Activity Load")

    # Map level selector
    map_level = st.selectbox(
        "Map Level",
        ["State Level", "District Level"],
        key="map_level"
    )

    # Get pre-computed map data
    if map_level == "State Level":
        df_map = compute_state_map_data()
        geojson = state_geojson
        location_col = state_col
        feature_key = f"properties.{STATE_GEO_KEY}"
    else:
        df_map = compute_district_map_data()
        geojson = district_geojson
        location_col = district_col
        feature_key = f"properties.{DISTRICT_GEO_KEY}"

    # Choropleth map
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

# --------------------------------------------------
# FORECAST SECTION - USING CACHED GLOBAL DATA
# --------------------------------------------------
with right:
    st.subheader("Demand Trend & Forecast")

    # Select state for forecast
    state_col_forecast = find_column(enrolment_forecast_df, ["state"])
    all_states = sorted(enrolment_forecast_df[state_col_forecast].unique())
    
    selected_state_forecast = st.selectbox(
        "Select State",
        all_states,
        key="state_forecast_selector"
    )

    # Data type radio
    trend_data_type = st.radio(
        "Select Data Type",
        ["Enrolment", "Demographic", "Biometric"],
        horizontal=True,
        key="forecast_data_type"
    )

    # Get forecast data
    if trend_data_type == "Enrolment":
        trend_df = enrolment_forecast_df.copy()
    elif trend_data_type == "Demographic":
        trend_df = demographic_forecast_df.copy()
    else:
        trend_df = biometric_forecast_df.copy()

    # Filter by state
    trend_df = trend_df[trend_df[state_col_forecast] == selected_state_forecast]

    # Get prediction columns
    prediction_cols = [c for c in trend_df.columns if "predicted" in c.lower()]

    if prediction_cols:
        trend_df["Total_Predicted_Demand"] = trend_df[prediction_cols].sum(axis=1)
        
        trend_df = (
            trend_df
            .groupby(MONTH_COL, as_index=False)["Total_Predicted_Demand"]
            .sum()
        )

        fig_trend = px.line(
            trend_df,
            x=MONTH_COL,
            y="Total_Predicted_Demand",
            markers=True,
            title=f"{trend_data_type} Demand Forecast (2026) — {selected_state_forecast}"
        )

        fig_trend.update_traces(
            line=dict(color="#F1C40F", width=3),
            marker=dict(size=8, color="#F1C40F"),
            fill="tozeroy",
            fillcolor="rgba(241, 196, 15, 0.2)"
        )

        fig_trend.update_layout(
            height=420,
            margin=dict(l=0, r=0, t=40, b=0),
            xaxis_title="Month",
            yaxis_title="Predicted Demand",
            template="plotly_dark",
            font=dict(color="white"),
            hovermode="x unified"
        )

        st.plotly_chart(
            fig_trend,
            use_container_width=True,
            config={"displayModeBar": False}
        )



# ==================================================
# FILTERED INSIGHTS SECTION
# ==================================================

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

# Compute filtered data immediately
if selected_data_type == "Enrolment":
    insight_df = enrolment_cleaned_df.copy()
elif selected_data_type == "Demographic":
    insight_df = demographic_cleaned_df.copy()
else:
    insight_df = biometric_cleaned_df.copy()

if selected_state != "All":
    insight_df = insight_df[insight_df[state_col] == selected_state]

if selected_district != "All":
    insight_df = insight_df[insight_df[district_col] == selected_district]

if selected_pincode != "All":
    insight_df = insight_df[insight_df[pincode_col].astype(str) == selected_pincode]

# ---- FILTERED INSIGHTS SECTION ----
st.divider()

# ==================================================
# POTENTIAL ANOMALIES + INSIGHTS
# ==================================================
stress_left, stress_right = st.columns([1.3, 1])

# ==================================================
# LEFT COLUMN - ANOMALIES
# ==================================================
with stress_left:

    st.subheader("Potential Anomalies")
    
    # CSS for dark mode support
    st.markdown("""
    <style>
    div[data-testid="stDataFrame"] {
        color: inherit;
    }
    </style>
    """, unsafe_allow_html=True)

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

    if metric_cols and not anomaly_df.empty:
        try:
            agg_df = anomaly_df.groupby(group_col, as_index=False)[metric_cols].sum()
            agg_df["Total Load"] = agg_df[metric_cols].sum(axis=1)

            mean_val = agg_df["Total Load"].mean()
            std_val = agg_df["Total Load"].std()

            if std_val > 0:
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
                    height=210,
                    hide_index=True
                )
            else:
                st.info("Insufficient variation in data for anomaly detection.")
        except Exception as e:
            st.warning(f"Unable to compute anomalies for the selected filters. Data may be unavailable.")
    elif not metric_cols:
        st.info("No metric columns available for anomaly detection.")
    else:
        st.warning("No data available for the selected region/state/district/pincode.")

    # ---- ACTION RECOMMENDATIONS ----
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
            background: rgba(248,250,252,0.9);
            border:1px solid #e5e7eb;
            border-radius:12px;
            padding:18px;
            margin-top:16px;
            color: #1f2937;">
            <h4>Action Recommendations</h4>
            <ul>
        """ + "".join([f"<li>{r}</li>" for r in recommendations]) + """
            </ul>
            <small>Top 5 regions by abnormal deviation | Data Type: """ + selected_data_type + """</small>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.info("No anomalies detected in filtered data.")

# ==================================================
# RIGHT COLUMN - DISTRIBUTION & SEVERITY
# ==================================================
with stress_right:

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

    if not donut_data.empty:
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

        fig.update_traces(textinfo="percent+label", textposition="auto")
        fig.update_layout(
            height=260,
            margin=dict(t=40, b=10),
            template="plotly_dark",
            font=dict(color="white")
        )
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Stress Severity Distribution")

    if 'agg_df' in locals() and not agg_df.empty and "z_score" in agg_df.columns:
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
            fig2.update_traces(textinfo="percent+label", textposition="auto")
            fig2.update_layout(
                height=260,
                margin=dict(t=40, b=10),
                template="plotly_dark",
                font=dict(color="white")
            )
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.warning("No severity data available for the selected filters.")
    else:
        st.warning("Insufficient data available for the selected region/state/district/pincode.")

st.divider()

# ==================================================
# DAILY AGE-GROUP TREND ANALYSIS
# ==================================================
st.subheader("Daily Update Trend by Age Groups")

trend_df = insight_df.copy()

if selected_data_type == "Enrolment":
    age_keywords = ["age"]
elif selected_data_type == "Demographic":
    age_keywords = ["demo"]
else:
    age_keywords = ["bio"]

date_col = find_column(trend_df, ["date", "day", "time"])

if not date_col:
    st.info("Date column not found for daily trend analysis.")
else:
    # Parse dates
    trend_df[date_col] = pd.to_datetime(
        trend_df[date_col],
        dayfirst=True,
        errors="coerce"
    )

    trend_df = trend_df.dropna(subset=[date_col])

    age_cols = [
        c for c in trend_df.columns
        if any(k in c.lower() for k in age_keywords)
    ]

    if not age_cols:
        st.info("No age-group data available for selected filters.")
    else:
        # Aggregate daily
        daily_trend = (
            trend_df
            .groupby(date_col)[age_cols]
            .sum()
            .reset_index()
            .sort_values(date_col)
        )

        # Melt for plotting
        daily_trend_melted = daily_trend.melt(
            id_vars=date_col,
            value_vars=age_cols,
            var_name="Age Group",
            value_name="Total Updates"
        )

        # Color mapping
        age_color_map = {}
        for col in age_cols:
            col_lower = col.lower()
            if "18" in col_lower or "greater" in col_lower:
                age_color_map[col] = "#C0392B"
            elif "5_17" in col_lower or "6_17" in col_lower:
                age_color_map[col] = "#E67E22"
            else:
                age_color_map[col] = "#F1C40F"

        # Line chart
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

st.caption("Data Sources: Cleaned Aadhaar Data & ML Forecasts (2026)")
