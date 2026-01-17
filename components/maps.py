import pandas as pd
import streamlit as st

from utils.geo import normalize_region_name


@st.cache_data(show_spinner=False)
def compute_state_map_data(
    enrolment_cleaned_df: pd.DataFrame,
    demographic_cleaned_df: pd.DataFrame,
    biometric_cleaned_df: pd.DataFrame,
    state_col: str,
    pincode_col: str,
) -> pd.DataFrame:
    """Aggregate map data at STATE level."""
    enrol_df = enrolment_cleaned_df.copy()
    demo_df = demographic_cleaned_df.copy()
    bio_df = biometric_cleaned_df.copy()

    for df in [enrol_df, demo_df, bio_df]:
        df[state_col] = df[state_col].apply(normalize_region_name)

    enrol_cols = [c for c in enrol_df.columns if "age" in c.lower()]
    enrol_df["Enrolment Updates"] = enrol_df[enrol_cols].sum(axis=1) if enrol_cols else 0

    demo_cols = [c for c in demo_df.columns if "demo" in c.lower()]
    demo_df["Demographic Updates"] = demo_df[demo_cols].sum(axis=1) if demo_cols else 0

    bio_cols = [c for c in bio_df.columns if "bio" in c.lower()]
    bio_df["Biometric Updates"] = bio_df[bio_cols].sum(axis=1) if bio_cols else 0

    enrol_agg = (
        enrol_df.groupby(state_col, as_index=False)
        .agg({"Enrolment Updates": "sum", pincode_col: "nunique"})
        .rename(columns={pincode_col: "Active Aadhaar Centres"})
    )

    demo_agg = demo_df.groupby(state_col, as_index=False)["Demographic Updates"].sum()
    bio_agg = bio_df.groupby(state_col, as_index=False)["Biometric Updates"].sum()

    df_map = (
        enrol_agg.merge(demo_agg, on=state_col, how="left")
        .merge(bio_agg, on=state_col, how="left")
        .fillna(0)
    )

    df_map["Total Load"] = (
        df_map["Enrolment Updates"] + df_map["Demographic Updates"] + df_map["Biometric Updates"]
    )
    return df_map


@st.cache_data(show_spinner=False)
def compute_district_map_data(
    enrolment_cleaned_df: pd.DataFrame,
    demographic_cleaned_df: pd.DataFrame,
    biometric_cleaned_df: pd.DataFrame,
    district_col: str,
    pincode_col: str,
) -> pd.DataFrame:
    """Aggregate map data at DISTRICT level."""
    enrol_df = enrolment_cleaned_df.copy()
    demo_df = demographic_cleaned_df.copy()
    bio_df = biometric_cleaned_df.copy()

    for df in [enrol_df, demo_df, bio_df]:
        df[district_col] = df[district_col].apply(normalize_region_name)

    enrol_cols = [c for c in enrol_df.columns if "age" in c.lower()]
    enrol_df["Enrolment Updates"] = enrol_df[enrol_cols].sum(axis=1) if enrol_cols else 0

    demo_cols = [c for c in demo_df.columns if "demo" in c.lower()]
    demo_df["Demographic Updates"] = demo_df[demo_cols].sum(axis=1) if demo_cols else 0

    bio_cols = [c for c in bio_df.columns if "bio" in c.lower()]
    bio_df["Biometric Updates"] = bio_df[bio_cols].sum(axis=1) if bio_cols else 0

    enrol_agg = (
        enrol_df.groupby(district_col, as_index=False)
        .agg({"Enrolment Updates": "sum", pincode_col: "nunique"})
        .rename(columns={pincode_col: "Active Aadhaar Centres"})
    )

    demo_agg = demo_df.groupby(district_col, as_index=False)["Demographic Updates"].sum()
    bio_agg = bio_df.groupby(district_col, as_index=False)["Biometric Updates"].sum()

    df_map = (
        enrol_agg.merge(demo_agg, on=district_col, how="left")
        .merge(bio_agg, on=district_col, how="left")
        .fillna(0)
    )

    df_map["Total Load"] = (
        df_map["Enrolment Updates"] + df_map["Demographic Updates"] + df_map["Biometric Updates"]
    )
    return df_map
