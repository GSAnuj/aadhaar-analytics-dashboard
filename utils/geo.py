import json
import pandas as pd
import streamlit as st
from pathlib import Path
from config import (
    STATE_GEO_KEY,
    DISTRICT_GEO_KEY,
    STATE_GEOJSON_PATH,
    DISTRICT_GEOJSON_PATH,
)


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


@st.cache_resource(show_spinner=False)
def normalize_geojson(geojson: dict, key: str) -> dict:
    """Normalize GeoJSON property names ONCE and cache"""
    for feature in geojson.get("features", []):
        props = feature.get("properties", {})
        if key in props:
            props[key] = normalize_region_name(props[key])
    return geojson


@st.cache_resource(show_spinner=False)
def load_geojson(state_path: str = STATE_GEOJSON_PATH,
                 district_path: str = DISTRICT_GEOJSON_PATH) -> tuple[dict, dict]:
    sp = Path(state_path)
    dp = Path(district_path)
    if not sp.exists():
        st.error(f"Missing GeoJSON: State map at '{state_path}'")
        st.stop()
    if not dp.exists():
        st.error(f"Missing GeoJSON: District map at '{district_path}'")
        st.stop()
    with open(state_path, "r") as f:
        state_geojson = json.load(f)
    with open(district_path, "r") as f:
        district_geojson = json.load(f)
    return state_geojson, district_geojson
