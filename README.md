# Digital World Tracker

A lightweight geospatial analysis tool that maps the global state of digital infrastructure and internet access. Built with Python, GeoPandas, Pydantic and Streamlit, the app downloads data automatically from Our World in Data and renders it as interactive choropleth maps with country-level breakdowns.

The project was independently designed and developed by me. The technical structure follows the same methodology as a group hackathon project completed during my degree (automated dataset download, GeoPandas merge pipeline, Pydantic-validated configuration, Streamlit app), but the topic, datasets, research questions, code and design choices are entirely my own original work.

---

## Why this topic

Internet access and digital infrastructure are among the most unequally distributed resources in the world. For companies like Google and Microsoft, whose core business depends on global connectivity, understanding where those gaps are and how they differ across dimensions (broadband vs mobile, overall access vs gender parity, raw coverage vs secure infrastructure) is directly relevant to market strategy, cloud expansion and product reach decisions. This project makes those patterns visible at a glance.

---

## What it shows

Five indicators, each displayed on a world choropleth map with a country-level breakdown chart:

| Indicator | Chart type |
|---|---|
| Internet Users (% of population) | Top 10 vs Bottom 10 |
| Mobile Subscriptions (per 100 people) | Top 15, with 100-subscription reference line |
| Fixed Broadband Subscriptions (per 100 people) | Top 10 vs Bottom 10 |
| Secure Internet Servers (per 1M people) | Top 15, log scale |
| ICT Service Exports (% of total service exports) | Top 10 vs Bottom 10 |

Each map uses the most recent available year per country. Missing data is shown in grey. The raw data table is available via an expander at the bottom of the app.

---

## Project Structure

```
digital-world-tracker/
├── app/
│   ├── __init__.py
│   ├── class_digital_data.py
│   ├── data_handler.py
│   └── streamlit_app.py
├── downloads/
├── notebooks/
├── tests/
│   ├── test_download.py
│   └── test_merge.py
├── .gitignore
├── LICENSE
├── README.md
├── conftest.py
├── main.py
└── requirements.txt
```

Data files go in `downloads/` (excluded from Git via `.gitignore`).

---

## Datasets

All datasets are downloaded automatically at runtime. No manual download required.

| Dataset | Source |
|---|---|
| Share of individuals using the internet | Our World in Data |
| Mobile cellular subscriptions per 100 people | Our World in Data |
| Fixed broadband subscriptions per 100 people | Our World in Data |
| Secure internet servers per 1 million people | Our World in Data |
| Secure Internet Servers (per 1M people) | World Bank (IT.NET.SECR.P6) |
| Women Using Internet (% of female population) | World Bank (IT.NET.USER.FE.ZS) |
| World map (country boundaries) | Natural Earth 110m |

Sources: [ourworldindata.org](https://ourworldindata.org) and [naturalearthdata.com](https://www.naturalearthdata.com)

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/mlamaralp/digital-world-tracker.git
cd digital-world-tracker
```

### 2. Create and activate a virtual environment

**macOS / Linux:**
```bash
python -m venv venv
source venv/bin/activate
```

**Windows (Command Prompt):**
```bash
python -m venv venv
venv\Scripts\activate.bat
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Usage

### Download datasets and verify the pipeline

```bash
python main.py
```

This downloads all datasets into `downloads/`, merges them with the world map, and prints the row count for each GeoDataFrame.

### Run the tests

**macOS / Linux / Windows (Command Prompt):**
```bash
pytest
```

**Windows (PowerShell):**
```bash
python -m pytest
```

### Run the Streamlit app

**macOS / Linux / Windows (Command Prompt):**
```bash
streamlit run app/streamlit_app.py
```

**Windows (PowerShell):**
```bash
python -m streamlit run app/streamlit_app.py
```

The app opens in your browser automatically.

---

## Code Overview

### `app/data_handler.py`

Contains two functions:

**`download_datasets(download_dir)`**
Downloads all five CSV datasets from Our World in Data and the Natural Earth shapefile ZIP into the specified directory. Returns a dictionary mapping dataset names to local file paths. Files already present on disk are not re-downloaded.

**`merge_datasets(downloaded_files)`**
For each dataset, keeps only the most recent non-null year per country, then merges with the Natural Earth world map using GeoPandas. The GeoDataFrame is always the left frame to preserve geometry. Returns a dictionary of merged GeoDataFrames, each with a `value` column and an `indicator_label` column.

### `app/class_digital_data.py`

Contains a Pydantic configuration model and the main data manager:

**`DigitalConfig`**
A Pydantic v2 model that validates the configuration passed to `DigitalData`. Ensures the downloads directory exists, creating it automatically if needed.

**`DigitalData`**
Central data manager for the project. On instantiation, calls `download_datasets()` and `merge_datasets()` automatically, then exposes five GeoDataFrames as named attributes: `internet_users`, `mobile_subscriptions`, `broadband_subscriptions`, `secure_servers` and `internet_gender_gap`. Also provides `list_available_maps()`, which returns all five as a labelled dictionary for use in the Streamlit app.

### `app/streamlit_app.py`

The main user-facing application:

**Dataset selector:** a sidebar dropdown to switch between the five indicators.

**World choropleth map:** countries coloured by indicator value using a clipped colour scale (2nd to 98th percentile) to avoid outlier distortion. Countries with no data shown in grey.

**Country breakdown chart:** tailored to each indicator: top 10 vs bottom 10 for share-based indicators; top 15 with a 100-subscription reference line for mobile (where values above 100 reflect multiple SIM ownership); top 15 on a log scale for secure servers, which are heavily right-skewed.

**Raw data table:** expandable section showing all countries, ISO codes, values and latest year.

### `tests/`

| File | What it tests |
|---|---|
| `test_download.py` | Files are downloaded, exist on disk, are non-empty, are readable by pandas, and the Natural Earth shapefile is present |
| `test_merge.py` | Results are GeoDataFrames, have a geometry column, have at least 100 rows, have a value column, and have at least 50 non-null values per indicator |

---

## Design Notes

**Hybrid data pipeline: two sources, one interface**

The project uses two different data sources depending on availability. Three indicators come from Our World in Data CSVs downloaded manually; the remaining two (secure internet servers and women using the internet) are fetched automatically at runtime via the World Bank REST API.

This was a deliberate decision rather than a workaround. The Our World in Data grapher URLs for those two indicators no longer resolve, which meant relying on them would silently break the pipeline for anyone cloning the repository. The World Bank API has stable, versioned endpoints and is the original upstream source that Our World in Data itself draws from, so going directly to it is both more robust and more transparent about provenance.

From the user's perspective, nothing changes: `python main.py` handles everything. Internally, `download_datasets()` routes each indicator to the right fetch function, and `merge_datasets()` normalises both into the same GeoDataFrame structure before anything reaches the Streamlit app. The two World Bank files are cached to disk on first run so subsequent sessions do not make redundant API calls.

**Colour scale clipping**

The choropleth uses the 2nd to 98th percentile of each indicator as the colour range. Without clipping, a single extreme outlier (a city-state with very high broadband penetration, for example) would compress all other variation into a narrow colour band and make the map unreadable.

**Log scale for secure servers**

This indicator spans roughly four orders of magnitude across countries. A linear scale would make every country except a handful of high-income ones appear identical. The log transformation is applied only in the bar chart; the choropleth uses the raw value with percentile clipping, which handles the skew adequately at the map level.

**Mobile subscriptions reference line**

Values above 100 subscriptions per 100 people indicate multiple SIM card ownership, which is common in countries with competing low-cost operators. The reference line at 100 makes this threshold immediately visible without requiring a footnote.

**Most recent year per country**

Rather than filtering to a single global year, the pipeline keeps the most recent non-null year per country. This maximises coverage, since different countries report to different schedules. The latest year is shown in the raw data table and in the coverage note below each map.

## Requirements

- Python 3.10+
- geopandas
- pandas
- requests
- pydantic
- streamlit
- matplotlib
- pytest

---

## License

MIT License.
