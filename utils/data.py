import pandas as pd
import streamlit as st
from pathlib import Path
from config import (
    CLEANED_ENROLMENT_PATH,
    CLEANED_DEMOGRAPHIC_PATH,
    CLEANED_BIOMETRIC_PATH,
    FORECAST_ENROLMENT_PATH,
    FORECAST_DEMOGRAPHIC_PATH,
    FORECAST_BIOMETRIC_PATH,
    ANOMALY_ENROLMENT_PATH,
    ANOMALY_DEMOGRAPHIC_PATH,
    ANOMALY_BIOMETRIC_PATH,
)


def _read_csv_safe(path: str, label: str) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        st.error(f"Missing file: {label} at '{path}'. Please ensure the dataset exists.")
        st.stop()
    try:
        return pd.read_csv(path)
    except Exception as e:
        st.error(f"Failed to read {label}: {e}")
        st.stop()


@st.cache_data(show_spinner=False)
def load_cleaned_data():
    return (
        _read_csv_safe(CLEANED_ENROLMENT_PATH, "Cleaned Enrolment"),
        _read_csv_safe(CLEANED_DEMOGRAPHIC_PATH, "Cleaned Demographic"),
        _read_csv_safe(CLEANED_BIOMETRIC_PATH, "Cleaned Biometric"),
    )


@st.cache_data(show_spinner=False)
def load_forecast_data():
    return (
        _read_csv_safe(FORECAST_ENROLMENT_PATH, "Forecast Enrolment"),
        _read_csv_safe(FORECAST_DEMOGRAPHIC_PATH, "Forecast Demographic"),
        _read_csv_safe(FORECAST_BIOMETRIC_PATH, "Forecast Biometric"),
    )


@st.cache_data(show_spinner=False)
def load_anomaly_data():
    return (
        _read_csv_safe(ANOMALY_ENROLMENT_PATH, "Anomaly Enrolment"),
        _read_csv_safe(ANOMALY_DEMOGRAPHIC_PATH, "Anomaly Demographic"),
        _read_csv_safe(ANOMALY_BIOMETRIC_PATH, "Anomaly Biometric"),
    )


@st.cache_data(show_spinner=False)
def compute_anomaly_count(enrolment_anomaly_df: pd.DataFrame,
                          demographic_anomaly_df: pd.DataFrame,
                          biometric_anomaly_df: pd.DataFrame) -> int:
    """Compute anomaly count from provided anomaly dataframes"""
    anomaly_combined_df = pd.concat(
        [enrolment_anomaly_df, demographic_anomaly_df, biometric_anomaly_df],
        ignore_index=True,
    )
    numeric_cols = anomaly_combined_df.select_dtypes(include="number").columns
    numeric_cols = [
        c for c in numeric_cols if anomaly_combined_df[c].std() not in (0, None)
    ]
    if not numeric_cols:
        return 0
    z_scores = (
        (anomaly_combined_df[numeric_cols] - anomaly_combined_df[numeric_cols].mean())
        / anomaly_combined_df[numeric_cols].std()
    ).abs()
    return int((z_scores > 3).any(axis=1).sum())


@st.cache_data(show_spinner=False)
def compute_active_centres(enrolment_cleaned_df: pd.DataFrame, pincode_col: str) -> int | str:
    """Compute count of active Aadhaar centres (unique pincodes)."""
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


@st.cache_data(show_spinner=False)
def compute_kpis(enrolment_cleaned_df: pd.DataFrame,
                 demographic_cleaned_df: pd.DataFrame,
                 biometric_cleaned_df: pd.DataFrame,
                 state_col: str,
                 district_col: str) -> dict:
    """Compute KPI values across cleaned datasets."""

    def compute_total(df: pd.DataFrame, keywords: list[str]) -> int:
        metric_cols = [c for c in df.columns if any(k in c.lower() for k in keywords)]
        if not metric_cols:
            return 0
        return int(df[metric_cols].sum().sum())

    uts = [
        "Andaman and Nicobar Islands",
        "Chandigarh",
        "Dadra and Nagar Haveli and Daman and Diu",
        "Lakshadweep",
        "Puducherry",
        "Ladakh",
        "Delhi",
        "Jammu and Kashmir",
    ]

    all_states = enrolment_cleaned_df[state_col].unique()
    active_uts = sum(1 for s in all_states if s in uts)
    active_states = len(all_states) - active_uts

    return {
        "total_enrolments": compute_total(enrolment_cleaned_df, ["age"]),
        "demographic_updates": compute_total(demographic_cleaned_df, ["demo"]),
        "biometric_updates": compute_total(biometric_cleaned_df, ["bio"]),
        "active_states": active_states,
        "active_uts": active_uts,
        "active_districts": int(biometric_cleaned_df[district_col].nunique()),
    }
