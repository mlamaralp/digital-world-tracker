import os
import zipfile
import requests
import pandas as pd
import geopandas as gpd

DATA_DIR = "data"

OWID_FILES = {
    "internet_users": "share-of-individuals-using-the-internet.csv",
    "mobile_subscriptions": "mobile-cellular-subscriptions-per-100-people.csv",
    "broadband_subscriptions": "broadband-penetration-by-country.csv",
}

WORLD_BANK_INDICATORS = {
    "secure_servers": {
        "code": "IT.NET.SECR.P6",
        "label": "Secure Internet Servers (per 1M people)",
    },
    "ict_exports": {
        "code": "BX.GSR.CCIS.ZS",
        "label": "ICT Service Exports (% of total service exports)",
    },
}

NATURAL_EARTH_URL = (
    "https://naciscdn.org/naturalearth/110m/cultural/ne_110m_admin_0_countries.zip"
)

INDICATOR_LABELS = {
    "internet_users": "Internet Users (% of population)",
    "mobile_subscriptions": "Mobile Subscriptions (per 100 people)",
    "broadband_subscriptions": "Fixed Broadband Subscriptions (per 100 people)",
    "secure_servers": "Secure Internet Servers (per 1M people)",
    "ict_exports": "ICT Service Exports (% of total service exports)",
}


def _fetch_world_bank(indicator_code: str, data_dir: str) -> str:
    os.makedirs(data_dir, exist_ok=True)
    safe_name = indicator_code.replace(".", "_")
    dest = os.path.join(data_dir, f"wb_{safe_name}.csv")

    if os.path.exists(dest):
        return dest

    records = []
    for mrv in [1, 3, 5, 10]:
        url = (
            f"https://api.worldbank.org/v2/country/all/indicator/{indicator_code}"
            f"?format=json&per_page=20000&mrv={mrv}"
        )
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        payload = response.json()
        if len(payload) < 2 or not payload[1]:
            continue
        for item in payload[1]:
            if item.get("value") is None:
                continue
            iso = item.get("countryiso3code", "")
            if not iso or len(iso) != 3:
                continue
            records.append({
                "country": item["country"]["value"],
                "code": iso,
                "year": int(item["date"]),
                "value": float(item["value"]),
            })
        if records:
            break

    if not records:
        raise ValueError(f"World Bank API returned no country-level data for {indicator_code}")

    df = pd.DataFrame(records)
    df.to_csv(dest, index=False)
    return dest


def _fetch_world_bank_all_years(indicator_code: str, data_dir: str) -> str:
    """Fetches all available years for a World Bank indicator."""
    os.makedirs(data_dir, exist_ok=True)
    safe_name = indicator_code.replace(".", "_")
    dest = os.path.join(data_dir, f"wb_{safe_name}_all.csv")

    if os.path.exists(dest):
        return dest

    url = (
        f"https://api.worldbank.org/v2/country/all/indicator/{indicator_code}"
        f"?format=json&per_page=20000"
    )
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    payload = response.json()

    total_pages = payload[0].get("pages", 1)
    all_items = list(payload[1]) if payload[1] else []

    for page in range(2, total_pages + 1):
        r = requests.get(url + f"&page={page}", timeout=60)
        r.raise_for_status()
        p = r.json()
        if p[1]:
            all_items.extend(p[1])

    records = []
    for item in all_items:
        if item.get("value") is None:
            continue
        iso = item.get("countryiso3code", "")
        if not iso or len(iso) != 3:
            continue
        records.append({
            "country": item["country"]["value"],
            "code": iso,
            "year": int(item["date"]),
            "value": float(item["value"]),
        })

    df = pd.DataFrame(records)
    df.to_csv(dest, index=False)
    return dest


def _download_natural_earth(data_dir: str) -> str:
    ne_zip = os.path.join(data_dir, "ne_110m_admin_0_countries.zip")
    ne_dir = os.path.join(data_dir, "natural_earth")
    if not os.path.exists(ne_dir):
        response = requests.get(NATURAL_EARTH_URL, timeout=60)
        response.raise_for_status()
        with open(ne_zip, "wb") as f:
            f.write(response.content)
        with zipfile.ZipFile(ne_zip, "r") as z:
            z.extractall(ne_dir)
    return ne_dir


def _load_world(ne_dir: str) -> gpd.GeoDataFrame:
    shp_path = None
    for fname in os.listdir(ne_dir):
        if fname.endswith(".shp"):
            shp_path = os.path.join(ne_dir, fname)
            break
    if shp_path is None:
        raise FileNotFoundError(f"No shapefile found in {ne_dir}")
    world = gpd.read_file(shp_path)
    world = world[["NAME", "ISO_A3", "REGION_WB", "geometry"]].rename(
        columns={"NAME": "country", "ISO_A3": "iso_a3", "REGION_WB": "region"}
    )
    return world


def _parse_owid(path: str) -> pd.DataFrame:
    """Parses an OWID CSV and returns a standardised long-format DataFrame."""
    df = pd.read_csv(path)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    rename = {}
    for col in df.columns:
        if col == "entity":
            rename[col] = "country_owid"
        elif col == "code":
            rename[col] = "code"
        elif col == "year":
            rename[col] = "year"
    df = df.rename(columns=rename)
    value_cols = [c for c in df.columns if c not in ("country_owid", "code", "year")]
    if not value_cols:
        raise ValueError(f"No value column found in {path}")
    value_col = value_cols[0]
    df = df.rename(columns={value_col: "value"})
    df = df[["country_owid", "code", "year", "value"]].dropna(subset=["value"])
    return df


def download_datasets(data_dir: str = DATA_DIR) -> dict:
    os.makedirs(data_dir, exist_ok=True)
    result = {}

    for name, filename in OWID_FILES.items():
        path = os.path.join(data_dir, filename)
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Expected OWID file not found: {path}\n"
                f"Please download it from Our World in Data and place it in '{data_dir}/'."
            )
        result[name] = path

    for name, config in WORLD_BANK_INDICATORS.items():
        result[name] = _fetch_world_bank(config["code"], data_dir)
        result[f"{name}_all"] = _fetch_world_bank_all_years(config["code"], data_dir)

    result["natural_earth"] = _download_natural_earth(data_dir)
    return result


def _get_latest(df: pd.DataFrame) -> pd.DataFrame:
    """Keeps only the most recent non-null year per country."""
    return (
        df.sort_values("year", ascending=False)
        .drop_duplicates(subset=["code"], keep="first")
        .copy()
    )


def merge_datasets(downloaded_files: dict) -> dict:
    """Returns two dicts: latest-year GeoDataFrames and full time-series DataFrames."""
    ne_dir = downloaded_files["natural_earth"]
    world = _load_world(ne_dir)

    latest_gdfs = {}
    timeseries_dfs = {}

    # OWID datasets
    owid_labels = {
        "internet_users": INDICATOR_LABELS["internet_users"],
        "mobile_subscriptions": INDICATOR_LABELS["mobile_subscriptions"],
        "broadband_subscriptions": INDICATOR_LABELS["broadband_subscriptions"],
    }

    for name, label in owid_labels.items():
        df = _parse_owid(downloaded_files[name])
        df["indicator"] = name
        df["indicator_label"] = label

        # Latest year per country — for the map
        latest = _get_latest(df).rename(columns={"year": "latest_year"})
        gdf = world.merge(latest, left_on="iso_a3", right_on="code", how="left")
        latest_gdfs[name] = gdf

        # All years — merge with world to get Natural Earth country name
        world_names = world[["iso_a3", "country", "region"]].copy()
        df = df.merge(world_names, left_on="code", right_on="iso_a3", how="left")
        timeseries_dfs[name] = df

    # World Bank datasets
    for name, config in WORLD_BANK_INDICATORS.items():
        label = config["label"]

        # Latest
        df_latest = pd.read_csv(downloaded_files[name])
        df_latest = df_latest[df_latest["code"].str.len() == 3].copy()
        df_latest["indicator"] = name
        df_latest["indicator_label"] = label
        df_latest = df_latest.rename(columns={"year": "latest_year"})
        gdf = world.merge(df_latest, left_on="iso_a3", right_on="code", how="left")
        latest_gdfs[name] = gdf

        # All years — merge with world to get country name from Natural Earth
        df_all = pd.read_csv(downloaded_files[f"{name}_all"])
        df_all = df_all[df_all["code"].str.len() == 3].copy()
        df_all["indicator"] = name
        df_all["indicator_label"] = label
        world_names = world[["iso_a3", "country", "region"]].copy()
        df_all = df_all.merge(world_names, left_on="code", right_on="iso_a3", how="left")
        timeseries_dfs[name] = df_all

    return latest_gdfs, timeseries_dfs
