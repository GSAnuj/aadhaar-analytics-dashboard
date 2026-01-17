import streamlit as st
from config import STYLE_BASE, STYLE_DF_DARK_SUPPORT


def inject_base_css() -> None:
    """Inject base layout CSS for the Streamlit app."""
    st.markdown(STYLE_BASE, unsafe_allow_html=True)


def inject_dark_df_css() -> None:
    """Ensure dataframe respects dark theme colors."""
    st.markdown(STYLE_DF_DARK_SUPPORT, unsafe_allow_html=True)
