import streamlit as st
import pandas as pd
import plotly.express as px

from utils.data import (
    load_cleaned_data,
    load_forecast_data,
    load_anomaly_data,
    compute_kpis,
    compute_anomaly_count,
    compute_active_centres,
)
from utils.helpers import find_column
from utils.geo import (
    STATE_GEO_KEY,
    DISTRICT_GEO_KEY,
    load_geojson,
    normalize_geojson,
    normalize_region_name,
)
from components.maps import compute_state_map_data, compute_district_map_data
from components.charts import (
    make_choropleth,
    make_forecast_line,
    make_donut,
    make_severity_pie,
    make_daily_trend_line,
)


def render_dashboard():
    # Minimal styling for scroll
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
        unsafe_allow_html=True,
    )

    st.title("Aadhaar Lifecycle Analytics & Planning Dashboard")

    # Load data
    enrolment_cleaned_df, demographic_cleaned_df, biometric_cleaned_df = load_cleaned_data()
    enrolment_forecast_df, demographic_forecast_df, biometric_forecast_df = load_forecast_data()
    enrolment_anomaly_df, demographic_anomaly_df, biometric_anomaly_df = load_anomaly_data()
    state_geojson, district_geojson = load_geojson()

    # Column detection
    state_col = find_column(enrolment_cleaned_df, ["state", "st"])
    district_col = find_column(enrolment_cleaned_df, ["district", "dist"])
    pincode_col = find_column(enrolment_cleaned_df, ["pincode", "pin"])

    if not all([state_col, district_col, pincode_col]):
        st.error("Required columns (state/district/pincode) not found in CSV")
        st.stop()

    # Normalize GeoJSON once
    state_geojson = normalize_geojson(state_geojson, STATE_GEO_KEY)
    district_geojson = normalize_geojson(district_geojson, DISTRICT_GEO_KEY)

    # Forecast columns
    STATE_COL_FORECAST = find_column(enrolment_forecast_df, ["state"]) or state_col
    MONTH_COL = find_column(enrolment_forecast_df, ["month", "date"]) or "month"

    # KPIs & Globals
    kpis = compute_kpis(
        enrolment_cleaned_df,
        demographic_cleaned_df,
        biometric_cleaned_df,
        state_col,
        district_col,
    )
    anomaly_count = compute_anomaly_count(
        enrolment_anomaly_df, demographic_anomaly_df, biometric_anomaly_df
    )
    active_centres = compute_active_centres(enrolment_cleaned_df, pincode_col)

    k1, k2, k3, k4, k5, k6, k7 = st.columns(7)
    k1.metric("Total Enrolments", f"{kpis['total_enrolments']:,}")
    k2.metric("Demographic Updates", f"{kpis['demographic_updates']:,}")
    k3.metric("Biometric Updates", f"{kpis['biometric_updates']:,}")
    k4.metric("Active States & UTs", kpis["active_states"] + kpis["active_uts"])
    k5.metric("Active Districts", kpis["active_districts"])
    k6.metric("Active Aadhaar Centres", f"{active_centres:,}" if active_centres != "N/A" else "N/A")
    k7.metric("Detected Anomalies", anomaly_count)

    st.divider()

    # Map & Forecast
    left, right = st.columns([1.3, 1])

    with left:
        st.subheader("Regional Aadhaar Activity Load")
        map_level = st.selectbox("Map Level", ["State Level", "District Level"], key="map_level")

        if map_level == "State Level":
            df_map = compute_state_map_data(
                enrolment_cleaned_df,
                demographic_cleaned_df,
                biometric_cleaned_df,
                state_col,
                pincode_col,
            )
            geojson = state_geojson
            location_col = state_col
            feature_key = f"properties.{STATE_GEO_KEY}"
        else:
            df_map = compute_district_map_data(
                enrolment_cleaned_df,
                demographic_cleaned_df,
                biometric_cleaned_df,
                district_col,
                pincode_col,
            )
            geojson = district_geojson
            location_col = district_col
            feature_key = f"properties.{DISTRICT_GEO_KEY}"

        fig_map = make_choropleth(df_map, geojson, location_col, feature_key, map_level)
        st.plotly_chart(fig_map, use_container_width=True, config={"displayModeBar": False})
        st.caption(
            "Hover to view enrolment, demographic, biometric updates and active Aadhaar centres."
        )

    with right:
        st.subheader("Demand Trend & Forecast")
        all_states = sorted(enrolment_forecast_df[STATE_COL_FORECAST].unique())
        selected_state_forecast = st.selectbox(
            "Select State", all_states, key="state_forecast_selector"
        )
        trend_data_type = st.radio(
            "Select Data Type", ["Enrolment", "Demographic", "Biometric"], horizontal=True, key="forecast_data_type"
        )

        if trend_data_type == "Enrolment":
            trend_df = enrolment_forecast_df.copy()
        elif trend_data_type == "Demographic":
            trend_df = demographic_forecast_df.copy()
        else:
            trend_df = biometric_forecast_df.copy()

        trend_df = trend_df[trend_df[STATE_COL_FORECAST] == selected_state_forecast]
        prediction_cols = [c for c in trend_df.columns if "predicted" in c.lower()]

        if prediction_cols:
            trend_df["Total_Predicted_Demand"] = trend_df[prediction_cols].sum(axis=1)
            trend_df = trend_df.groupby(MONTH_COL, as_index=False)["Total_Predicted_Demand"].sum()
            fig_trend = make_forecast_line(trend_df, MONTH_COL, trend_data_type, selected_state_forecast)
            st.plotly_chart(fig_trend, use_container_width=True, config={"displayModeBar": False})

    # Sidebar filters
    st.sidebar.header("Detailed Insights Filters")
    all_states = sorted(enrolment_cleaned_df[state_col].dropna().unique())
    selected_state = st.sidebar.selectbox("Select State", ["All"] + all_states)

    district_df = (
        enrolment_cleaned_df
        if selected_state == "All"
        else enrolment_cleaned_df[enrolment_cleaned_df[state_col] == selected_state]
    )
    all_districts = sorted(district_df[district_col].dropna().unique())
    selected_district = st.sidebar.selectbox("Select District", ["All"] + all_districts)

    pincode_df = district_df if selected_district == "All" else district_df[district_df[district_col] == selected_district]
    all_pincodes = sorted(pincode_df[pincode_col].astype(str).unique())
    selected_pincode = st.sidebar.selectbox("Select Pincode", ["All"] + all_pincodes)

    selected_data_type = st.sidebar.radio("Select Data Type", ["Enrolment", "Demographic", "Biometric"])

    # Filtered insight data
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

    st.divider()

    # Anomalies + Insights
    stress_left, stress_right = st.columns([1.3, 1])

    with stress_left:
        st.subheader("Potential Anomalies")
        st.markdown(
            """
            <style>
            div[data-testid="stDataFrame"] { color: inherit; }
            </style>
            """,
            unsafe_allow_html=True,
        )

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
                        agg_df.assign(abs_z=agg_df["z_score"].abs())
                        .sort_values("abs_z", ascending=False)
                        .head(5)
                    )
                    anomalies["Status"] = "Flagged"
                    anomalies["Change (%)"] = anomalies["Change (%)"].apply(
                        lambda x: f"↑ {abs(x)}%" if x >= 0 else f"↓ {abs(x)}%"
                    )
                    anomalies.rename(columns={group_col: level_label}, inplace=True)
                    display_df = anomalies[[level_label, "Change (%)", "Status"]]
                    st.dataframe(display_df, use_container_width=True, height=210, hide_index=True)
                else:
                    st.info("Insufficient variation in data for anomaly detection.")
            except Exception:
                st.warning("Unable to compute anomalies for the selected filters. Data may be unavailable.")
        elif not metric_cols:
            st.info("No metric columns available for anomaly detection.")
        else:
            st.warning("No data available for the selected region/state/district/pincode.")

        if not display_df.empty:
            affected = display_df[level_label].tolist()
            recommendations = []
            if selected_data_type == "Biometric":
                recommendations += [
                    f"Deploy additional biometric kits in high-stress {level_label.lower()}s such as **{affected[0]}**.",
                    "Conduct biometric device audits in flagged regions.",
                ]
            elif selected_data_type == "Demographic":
                recommendations += [
                    f"Initiate focused demographic correction drives in regions like **{affected[0]}**.",
                    "Strengthen document validation workflows.",
                ]
            else:
                recommendations += [
                    f"Plan targeted enrolment camps in high-growth centres such as **{affected[0]}**.",
                    "Reallocate staff capacity to handle enrolment surges.",
                ]
            recommendations += [
                f"Prioritise monitoring of the top {len(affected)} flagged regions.",
                "Review anomaly trends monthly to prevent sustained overload.",
            ]
            st.markdown(
                """
                <div style="
                    background: rgba(248,250,252,0.9);
                    border:1px solid #e5e7eb;
                    border-radius:12px;
                    padding:18px;
                    margin-top:16px;
                    color: #1f2937;">
                    <h4>Action Recommendations</h4>
                    <ul>
                """
                + "".join([f"<li>{r}</li>" for r in recommendations])
                + """
                    </ul>
                    <small>Top 5 regions by abnormal deviation | Data Type: """
                + selected_data_type
                + """</small>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.info("No anomalies detected in filtered data.")

    with stress_right:
        st.subheader("Update Distribution")

        def sum_updates(df, key):
            cols = [c for c in df.columns if key in c.lower()]
            return df[cols].sum().sum() if cols else 0

        donut_data = pd.DataFrame(
            {
                "Type": ["Enrolment", "Demographic", "Biometric"],
                "Value": [
                    sum_updates(enrolment_cleaned_df, "age"),
                    sum_updates(demographic_cleaned_df, "demo"),
                    sum_updates(biometric_cleaned_df, "bio"),
                ],
            }
        ).query("Value > 0")

        if not donut_data.empty:
            st.plotly_chart(make_donut(donut_data), use_container_width=True)

        st.subheader("Stress Severity Distribution")
        if 'agg_df' in locals() and isinstance(agg_df, pd.DataFrame) and not agg_df.empty and "z_score" in agg_df.columns:
            severity = agg_df.copy()
            severity["Severity"] = severity["z_score"].apply(
                lambda z: "Critical" if z >= 3 else "High" if z >= 2 else "Moderate" if z >= 1.5 else None
            )
            sev_counts = severity.dropna(subset=["Severity"]).groupby("Severity").size().reset_index(name="Count")
            if not sev_counts.empty:
                st.plotly_chart(make_severity_pie(sev_counts), use_container_width=True)
            else:
                st.warning("No severity data available for the selected filters.")
        else:
            st.warning("Insufficient data available for the selected region/state/district/pincode.")

    st.divider()

    # Daily age-group trends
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
        trend_df[date_col] = pd.to_datetime(trend_df[date_col], dayfirst=True, errors="coerce")
        trend_df = trend_df.dropna(subset=[date_col])
        age_cols = [c for c in trend_df.columns if any(k in c.lower() for k in age_keywords)]
        if not age_cols:
            st.info("No age-group data available for selected filters.")
        else:
            daily_trend = (
                trend_df.groupby(date_col)[age_cols].sum().reset_index().sort_values(date_col)
            )
            daily_trend_melted = daily_trend.melt(
                id_vars=date_col,
                value_vars=age_cols,
                var_name="Age Group",
                value_name="Total Updates",
            )
            age_color_map = {}
            for col in age_cols:
                col_lower = col.lower()
                if "18" in col_lower or "greater" in col_lower:
                    age_color_map[col] = "#C0392B"
                elif "5_17" in col_lower or "6_17" in col_lower:
                    age_color_map[col] = "#E67E22"
                else:
                    age_color_map[col] = "#F1C40F"
            fig_daily_trend = make_daily_trend_line(
                daily_trend_melted, date_col, selected_data_type, age_color_map
            )
            st.plotly_chart(fig_daily_trend, use_container_width=True, config={"displayModeBar": False})
            st.caption(
                f"Daily trend segmented by age groups | Data Type: {selected_data_type}"
            )

    st.caption("Data Sources: Cleaned Aadhaar Data & ML Forecasts (2026)")
