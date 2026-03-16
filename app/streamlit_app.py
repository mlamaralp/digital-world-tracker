import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import geopandas as gpd

from app.class_digital_data import DigitalData
from app.data_handler import INDICATOR_LABELS

# --------------------------------------------------------------------------- #
# Page config
# --------------------------------------------------------------------------- #
st.set_page_config(
    page_title="Digital World Tracker",
    layout="wide",
)

# --------------------------------------------------------------------------- #
# Load data
# --------------------------------------------------------------------------- #
@st.cache_resource(show_spinner="Loading datasets...")
def load_data() -> DigitalData:
    return DigitalData()

data = load_data()

# --------------------------------------------------------------------------- #
# Navigation
# --------------------------------------------------------------------------- #
st.sidebar.title("Digital World Tracker")
page = st.sidebar.radio(
    "Navigate",
    ["World Map", "Country Comparison", "Temporal Evolution"],
)

INDICATOR_OPTIONS = list(INDICATOR_LABELS.values())
KEY_BY_LABEL = {v: k for k, v in INDICATOR_LABELS.items()}

# =========================================================================== #
# PAGE 1: WORLD MAP
# =========================================================================== #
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
        "Grey countries have no data reported. Use the rankings below the map to identify the strongest and weakest performers."
    )

    selected_label = st.selectbox("Select an indicator", INDICATOR_OPTIONS)
    selected_key = KEY_BY_LABEL[selected_label]
    gdf = data.latest_maps[selected_key]

    # Map
    fig, ax = plt.subplots(1, 1, figsize=(14, 6))
    gdf_valid = gdf.dropna(subset=["value"])
    gdf_missing = gdf[gdf["value"].isna()]

    vmin = gdf_valid["value"].quantile(0.02) if not gdf_valid.empty else 0
    vmax = gdf_valid["value"].quantile(0.98) if not gdf_valid.empty else 1

    gdf_valid.plot(
        column="value",
        ax=ax,
        cmap="YlOrRd",
        vmin=vmin,
        vmax=vmax,
        legend=True,
        legend_kwds={
            "label": selected_label,
            "orientation": "horizontal",
            "shrink": 0.5,
            "pad": 0.02,
        },
        edgecolor="#cccccc",
        linewidth=0.3,
    )
    gdf_missing.plot(ax=ax, color="#e0e0e0", edgecolor="#cccccc", linewidth=0.3)
    ax.set_axis_off()
    st.pyplot(fig)
    plt.close(fig)

    n_valid = gdf["value"].notna().sum()
    year_vals = gdf["latest_year"].dropna()
    year_info = f"{int(year_vals.min())}–{int(year_vals.max())}" if not year_vals.empty else "N/A"
    st.caption(f"{n_valid} of {len(gdf)} countries have data. Latest year range: {year_info}.")

    # Top / bottom table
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

    with st.expander("Full data table"):
        st.dataframe(
            gdf[["country", "iso_a3", "region", "value", "latest_year"]].dropna(subset=["value"])
            .sort_values("value", ascending=False)
            .reset_index(drop=True)
            .rename(columns={"country": "Country", "iso_a3": "ISO", "region": "Region", "value": selected_label, "latest_year": "Year"}),
            use_container_width=True,
        )

# =========================================================================== #
# PAGE 2: COUNTRY COMPARISON
# =========================================================================== #
elif page == "Country Comparison":
    st.title("Country Comparison")
    st.markdown(
        "Digital development rarely moves uniformly across indicators. A country can have near-universal mobile coverage "
        "but very limited fixed broadband, or a strong ICT export sector with low household internet penetration. "
        "This view lets you compare up to 5 countries across all five indicators simultaneously, "
        "revealing those structural imbalances at a glance."
    )
    st.markdown(
        "The normalised comparison at the bottom rescales every indicator to a 0–100 score based on the global minimum and maximum, "
        "so countries can be ranked across metrics that otherwise have incompatible units."
    )

    combined = data.get_combined_latest()
    all_countries = sorted(combined["country"].dropna().unique().tolist())

    default_countries = [c for c in ["United States of America", "Germany", "Brazil", "India", "Nigeria"] if c in all_countries]
    selected_countries = st.multiselect(
        "Select countries to compare (up to 5)",
        options=all_countries,
        default=default_countries[:5],
        max_selections=5,
    )

    if not selected_countries:
        st.info("Select at least one country to compare.")
        st.stop()

    filtered = combined[combined["country"].isin(selected_countries)]
    pivot = filtered.pivot_table(index="indicator_label", columns="country", values="value")

    st.subheader("Values by indicator")
    st.dataframe(pivot.style.format("{:.1f}"), use_container_width=True)

    # Radar-style bar chart per indicator
    st.subheader("Bar charts by indicator")
    indicators = list(INDICATOR_LABELS.values())
    n_indicators = len(indicators)
    fig, axes = plt.subplots(1, n_indicators, figsize=(4 * n_indicators, 4))

    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]

    for i, ind_label in enumerate(indicators):
        ax = axes[i]
        subset = filtered[filtered["indicator_label"] == ind_label].set_index("country")["value"]
        subset = subset.reindex(selected_countries).dropna()

        bars = ax.bar(
            range(len(subset)),
            subset.values,
            color=colors[:len(subset)],
            edgecolor="white",
            linewidth=0.5,
        )
        ax.set_xticks(range(len(subset)))
        ax.set_xticklabels(subset.index, rotation=30, ha="right", fontsize=8)
        ax.set_title(ind_label.replace(" (", "\n("), fontsize=8, pad=4)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}"))

    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    # Normalised comparison (0-100 scale per indicator)
    st.subheader("Normalised comparison (0 = lowest, 100 = highest globally)")
    st.markdown(
        "Each indicator is rescaled to 0–100 based on the global min and max, "
        "so values are comparable across indicators with different units."
    )

    norm_rows = []
    for key, label in INDICATOR_LABELS.items():
        gdf_all = data.latest_maps[key]
        global_min = gdf_all["value"].min()
        global_max = gdf_all["value"].max()
        rng = global_max - global_min if global_max != global_min else 1
        # country column is always from Natural Earth (left frame of merge)
        country_col_map = "country" if "country" in gdf_all.columns else None
        if country_col_map is None:
            continue
        for country in selected_countries:
            row = gdf_all[gdf_all[country_col_map] == country]
            if row.empty or row["value"].isna().all():
                continue
            raw = row["value"].values[0]
            norm = (raw - global_min) / rng * 100
            norm_rows.append({"Country": country, "Indicator": label, "Score": norm})

    if norm_rows:
        norm_df = pd.DataFrame(norm_rows)
        norm_pivot = norm_df.pivot(index="Indicator", columns="Country", values="Score")
        fig2, ax2 = plt.subplots(figsize=(10, 4))
        x = range(len(norm_pivot))
        width = 0.8 / len(selected_countries)
        for j, country in enumerate(selected_countries):
            if country not in norm_pivot.columns:
                continue
            offset = (j - len(selected_countries) / 2 + 0.5) * width
            ax2.bar(
                [xi + offset for xi in x],
                norm_pivot[country].values,
                width=width,
                label=country,
                color=colors[j],
                edgecolor="white",
                linewidth=0.5,
            )
        ax2.set_xticks(list(x))
        ax2.set_xticklabels(
            [label.replace(" (", "\n(") for label in norm_pivot.index],
            fontsize=8,
        )
        ax2.set_ylabel("Normalised score (0–100)")
        ax2.set_ylim(0, 105)
        ax2.legend(fontsize=8)
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)
        fig2.tight_layout()
        st.pyplot(fig2)
        plt.close(fig2)

# =========================================================================== #
# PAGE 3: TEMPORAL EVOLUTION
# =========================================================================== #
elif page == "Temporal Evolution":
    st.title("Temporal Evolution")
    st.markdown(
        "Snapshots of a single year can be misleading: a country's current position is the result of decades of investment, "
        "policy decisions, and external shocks. This view tracks how each indicator has evolved over time, "
        "making it possible to identify which countries are converging toward digital maturity, "
        "which are stagnating despite economic growth, and where the pace of change accelerated or reversed."
    )
    st.markdown(
        "The summary table below the chart quantifies the absolute and percentage change over the selected period, "
        "so trajectories can be compared directly rather than inferred visually."
    )

    selected_label = st.selectbox("Select an indicator", INDICATOR_OPTIONS)
    selected_key = KEY_BY_LABEL[selected_label]
    ts_df = data.timeseries[selected_key]

    all_countries = sorted(ts_df["country"].dropna().unique().tolist()) if "country" in ts_df.columns else sorted(ts_df["country_owid"].dropna().unique().tolist())

    country_col = "country" if "country" in ts_df.columns else "country_owid"

    default_countries_ts = [c for c in ["United States of America", "Germany", "Brazil", "India", "Nigeria", "China"] if c in all_countries]
    selected_countries = st.multiselect(
        "Select countries to compare (up to 8)",
        options=all_countries,
        default=default_countries_ts[:8],
        max_selections=8,
    )

    if not selected_countries:
        st.info("Select at least one country.")
        st.stop()

    filtered = ts_df[ts_df[country_col].isin(selected_countries)].copy()

    if filtered.empty:
        st.warning("No data available for the selected countries and indicator.")
        st.stop()

    year_min = int(filtered["year"].min())
    year_max = int(filtered["year"].max())

    if year_min < year_max:
        year_range = st.slider("Year range", year_min, year_max, (year_min, year_max))
        filtered = filtered[(filtered["year"] >= year_range[0]) & (filtered["year"] <= year_range[1])]

    fig, ax = plt.subplots(figsize=(12, 5))
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#7f7f7f"]

    for i, country in enumerate(selected_countries):
        country_data = filtered[filtered[country_col] == country].sort_values("year")
        if country_data.empty:
            continue
        ax.plot(
            country_data["year"],
            country_data["value"],
            marker="o",
            markersize=4,
            linewidth=2,
            label=country,
            color=colors[i % len(colors)],
        )

    ax.set_xlabel("Year", fontsize=10)
    ax.set_ylabel(selected_label, fontsize=10)
    ax.legend(fontsize=9, loc="best")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    # Summary table: first year, last year, change
    st.subheader("Change over selected period")
    summary_rows = []
    for country in selected_countries:
        cd = filtered[filtered[country_col] == country].sort_values("year").dropna(subset=["value"])
        if len(cd) < 2:
            continue
        first_val = cd.iloc[0]["value"]
        last_val = cd.iloc[-1]["value"]
        first_year = int(cd.iloc[0]["year"])
        last_year = int(cd.iloc[-1]["year"])
        change = last_val - first_val
        # Only show % change when the starting value is meaningful (above 1)
        if first_val > 1:
            pct_change = round(change / first_val * 100, 1)
        else:
            pct_change = "N/A"
        summary_rows.append({
            "Country": country,
            "First year": first_year,
            "Last year": last_year,
            "First value": round(first_val, 2),
            "Last value": round(last_val, 2),
            "Absolute change": round(change, 2),
            "% change": pct_change,
        })

    if summary_rows:
        st.dataframe(pd.DataFrame(summary_rows).set_index("Country"), use_container_width=True)
