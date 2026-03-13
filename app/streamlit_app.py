import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
from app.class_digital_data import DigitalData
from app.data_handler import INDICATOR_LABELS

st.set_page_config(page_title="Digital World Tracker", layout="wide")


@st.cache_resource(show_spinner="Loading datasets...")
def load_data() -> DigitalData:
    return DigitalData()


data = load_data()

st.sidebar.title("Digital World Tracker")
page = st.sidebar.radio("Navigate", ["World Map", "Country Comparison", "Temporal Evolution"])

INDICATOR_OPTIONS = list(INDICATOR_LABELS.values())
KEY_BY_LABEL = {v: k for k, v in INDICATOR_LABELS.items()}

if page == "World Map":
    st.title("Digital World Tracker")
    st.markdown(
        "The global digital divide is one of the defining inequalities of the 21st century. "
        "Access to the internet, mobile connectivity, and secure digital infrastructure are not evenly distributed: "
        "they follow fault lines of income, geography, and institutional capacity that closely mirror other development gaps. "
        "This tool maps five indicators of digital adoption and infrastructure across 170+ countries, "
        "using the most recent available data from Our World in Data and the World Bank."
    )
    st.markdown("---")
    st.subheader("World Map")
    st.markdown("Select an indicator to explore.")

elif page == "Country Comparison":
    st.title("Country Comparison")
    st.markdown("Coming soon.")

elif page == "Temporal Evolution":
    st.title("Temporal Evolution")
    st.markdown("Coming soon.")
