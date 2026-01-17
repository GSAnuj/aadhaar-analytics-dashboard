import json
import pandas as pd
import streamlit as st

STATE_GEO_KEY = "st_nm"
DISTRICT_GEO_KEY = "district"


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
def load_geojson(state_path: str = "map/states/india_state.geojson",
                 district_path: str = "map/districts/india_districts.geojson") -> tuple[dict, dict]:
    with open(state_path, "r") as f:
        state_geojson = json.load(f)
    with open(district_path, "r") as f:
        district_geojson = json.load(f)
    return state_geojson, district_geojson
