import plotly.express as px
from config import COLOR_ENROLMENT, COLOR_DEMOGRAPHIC, COLOR_BIOMETRIC


def make_choropleth(df_map, geojson, location_col, feature_key, map_level: str):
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
            location_col: False,
        },
        title=f"Total Aadhaar Activity Load ({map_level})",
    )

    fig_map.update_geos(
        fitbounds="locations", visible=False, projection_scale=5.2, center={"lat": 22.5, "lon": 79}
    )
    fig_map.update_layout(height=420, margin=dict(l=0, r=0, t=40, b=0))
    return fig_map


def make_forecast_line(trend_df, month_col: str, data_type: str, state_name: str):
    # Rename column for better readability
    trend_df_copy = trend_df.copy()
    trend_df_copy["Total Predicted Demand"] = trend_df_copy["Total_Predicted_Demand"]
    
    fig_trend = px.line(
        trend_df_copy,
        x=month_col,
        y="Total Predicted Demand",
        markers=True,
        title=f"{data_type} Demand Forecast (2026) — {state_name}",
    )
    fig_trend.update_traces(
        line=dict(color=COLOR_ENROLMENT, width=3),
        marker=dict(size=8, color=COLOR_ENROLMENT),
        fill="tozeroy",
        fillcolor="rgba(241, 196, 15, 0.2)",
        hovertemplate="<b>%{x}</b><br>Total Predicted Demand: %{y:,.0f}<extra></extra>",
    )
    fig_trend.update_layout(
        height=420,
        margin=dict(l=0, r=0, t=40, b=0),
        xaxis_title="Month",
        yaxis_title="Predicted Demand",
        yaxis=dict(tickformat=","),
        template="plotly_dark",
        font=dict(color="white"),
        hovermode="x unified",
    )
    return fig_trend


def make_donut(donut_data):
    fig = px.pie(
        donut_data,
        names="Type",
        values="Value",
        hole=0.55,
        color="Type",
        color_discrete_map={
            "Enrolment": COLOR_ENROLMENT,
            "Demographic": COLOR_DEMOGRAPHIC,
            "Biometric": COLOR_BIOMETRIC,
        },
    )
    fig.update_traces(textinfo="percent+label", textposition="auto")
    fig.update_layout(height=260, margin=dict(t=40, b=10), template="plotly_dark", font=dict(color="white"))
    return fig


def make_severity_pie(sev_counts):
    fig2 = px.pie(
        sev_counts,
        names="Severity",
        values="Count",
        hole=0.55,
        color="Severity",
        color_discrete_map={
            "Critical": COLOR_BIOMETRIC,
            "High": COLOR_DEMOGRAPHIC,
            "Moderate": COLOR_ENROLMENT,
        },
    )
    fig2.update_traces(textinfo="percent+label", textposition="auto")
    fig2.update_layout(height=260, margin=dict(t=40, b=10), template="plotly_dark", font=dict(color="white"))
    return fig2


def make_daily_trend_line(daily_trend_melted, date_col: str, data_type: str, color_map: dict):
    fig_daily_trend = px.line(
        daily_trend_melted,
        x=date_col,
        y="Total Updates",
        color="Age Group",
        markers=True,
        color_discrete_map=color_map,
        title=f"Daily {data_type} Trend by Age Groups",
    )
    fig_daily_trend.update_traces(line=dict(width=2.5), marker=dict(size=6))
    fig_daily_trend.update_layout(
        height=420,
        xaxis_title="Date",
        yaxis_title="Number of Updates",
        legend_title="Age Groups",
        margin=dict(l=20, r=20, t=60, b=20),
    )
    return fig_daily_trend
