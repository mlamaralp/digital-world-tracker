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

NATURAL_EARTH_URL = (
    "https://naciscdn.org/naturalearth/110m/cultural/ne_110m_admin_0_countries.zip"
)

INDICATOR_LABELS = {
    "internet_users": "Internet Users (% of population)",
    "mobile_subscriptions": "Mobile Subscriptions (per 100 people)",
    "broadband_subscriptions": "Fixed Broadband Subscriptions (per 100 people)",
}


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
    result["natural_earth"] = _download_natural_earth(data_dir)
    return result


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
    df = pd.read_csv(path)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    rename = {}
    for col in df.columns:
        if col == "entity":
            rename[col] = "country_owid"
    df = df.rename(columns=rename)
    value_cols = [c for c in df.columns if c not in ("country_owid", "code", "year")]
    if not value_cols:
        raise ValueError(f"No value column found in {path}")
    df = df.rename(columns={value_cols[0]: "value"})
    return df[["country_owid", "code", "year", "value"]].dropna(subset=["value"])


def _get_latest_year(df: pd.DataFrame) -> pd.DataFrame:
    """
    Keeps only the most recent non-null year per country.
    Rather than filtering to a single global year, this maximises coverage
    since different countries report to different schedules.
    """
    return (
        df.sort_values("year", ascending=False)
        .drop_duplicates(subset=["code"], keep="first")
        .copy()
    )


def merge_datasets(downloaded_files: dict) -> dict:
    """
    Merges each OWID CSV with the Natural Earth world map.
    The GeoDataFrame is always the left frame to preserve geometry.
    Returns a dictionary of merged GeoDataFrames.
    """
    ne_dir = downloaded_files["natural_earth"]
    world = _load_world(ne_dir)
    merged = {}
    for name, label in INDICATOR_LABELS.items():
        df = _parse_owid(downloaded_files[name])
        df["indicator_label"] = label
        df = _get_latest_year(df).rename(columns={"year": "latest_year"})
        gdf = world.merge(df, left_on="iso_a3", right_on="code", how="left")
        merged[name] = gdf
    return merged
