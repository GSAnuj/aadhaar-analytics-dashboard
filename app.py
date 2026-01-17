import streamlit as st
from views.dashboard import render_dashboard
from config import PAGE_TITLE, PAGE_LAYOUT

st.set_page_config(page_title=PAGE_TITLE, layout=PAGE_LAYOUT)

if __name__ == "__main__":
    render_dashboard()
