import streamlit as st
from views.dashboard import render_dashboard

st.set_page_config(
    page_title="Aadhaar Lifecycle Analytics & Planning Dashboard",
    layout="wide",
)

if __name__ == "__main__":
    render_dashboard()
