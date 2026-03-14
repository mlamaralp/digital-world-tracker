import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import matplotlib.pyplot as plt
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
    st.markdown(
        "Choropleth map of the selected indicator using the most recent available value per country. "
        "Grey countries have no data reported."
    )

    selected_label = st.selectbox("Select an indicator", INDICATOR_OPTIONS)
    selected_key = KEY_BY_LABEL[selected_label]
    gdf = data.latest_maps[selected_key]

    fig, ax = plt.subplots(1, 1, figsize=(14, 6))
    gdf_valid = gdf.dropna(subset=["value"])
    gdf_missing = gdf[gdf["value"].isna()]
    vmin = gdf_valid["value"].quantile(0.02) if not gdf_valid.empty else 0
    vmax = gdf_valid["value"].quantile(0.98) if not gdf_valid.empty else 1
    gdf_valid.plot(
        column="value", ax=ax, cmap="YlOrRd", vmin=vmin, vmax=vmax,
        legend=True,
        legend_kwds={"label": selected_label, "orientation": "horizontal", "shrink": 0.5, "pad": 0.02},
        edgecolor="#cccccc", linewidth=0.3,
    )
    gdf_missing.plot(ax=ax, color="#e0e0e0", edgecolor="#cccccc", linewidth=0.3)
    ax.set_axis_off()
    st.pyplot(fig)
    plt.close(fig)

    n_valid = gdf["value"].notna().sum()
    year_vals = gdf["latest_year"].dropna()
    year_info = f"{int(year_vals.min())}-{int(year_vals.max())}" if not year_vals.empty else "N/A"
    st.caption(f"{n_valid} of {{len(gdf)}} countries have data. Latest year range: {year_info}.")

    st.subheader("Rankings")
    col1, col2 = st.columns(2)
    df_rank = gdf[["country", "value", "latest_year"]].dropna().sort_values("value", ascending=False).reset_index(drop=True)
    df_rank.index += 1
    with col1:
        st.markdown("**Top 15**")
        st.dataframe(df_rank.head(15).rename(columns={"country": "Country", "value": selected_label, "latest_year": "Year"}), use_container_width=True)
    with col2:
        st.markdown("**Bottom 15**")
        st.dataframe(df_rank.tail(15).sort_values("value").reset_index(drop=True).rename(columns={"country": "Country", "value": selected_label, "latest_year": "Year"}), use_container_width=True)

elif page == "Country Comparison":
    st.title("Country Comparison")
    st.markdown("Coming soon.")

elif page == "Temporal Evolution":
    st.title("Temporal Evolution")
    st.markdown("Coming soon.")
