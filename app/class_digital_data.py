import os
from pydantic import BaseModel, field_validator
import geopandas as gpd
import pandas as pd

from app.data_handler import download_datasets, merge_datasets, INDICATOR_LABELS


class DigitalConfig(BaseModel):
    """
    Pydantic configuration model for DigitalData.
    Validates that the data directory exists or creates it automatically.
    """
    download_dir: str = "data"

    @field_validator("download_dir")
    @classmethod
    def ensure_dir_exists(cls, v: str) -> str:
        os.makedirs(v, exist_ok=True)
        return v


class DigitalData:
    """
    Central data manager for the Digital World Tracker project.

    On instantiation, downloads all datasets and merges them with the
    Natural Earth world map. Exposes two data structures:

    latest_maps : dict of gpd.GeoDataFrame
        One GeoDataFrame per indicator with the most recent available value
        per country. Used for the choropleth map and ranking views.

    timeseries : dict of pd.DataFrame
        One DataFrame per indicator with all available years per country.
        Used for the temporal evolution view.

    Attributes
    ----------
    internet_users : gpd.GeoDataFrame
    mobile_subscriptions : gpd.GeoDataFrame
    broadband_subscriptions : gpd.GeoDataFrame
    secure_servers : gpd.GeoDataFrame
    ict_exports : gpd.GeoDataFrame
    """

    INDICATOR_KEYS = [
        "internet_users",
        "mobile_subscriptions",
        "broadband_subscriptions",
        "secure_servers",
        "ict_exports",
    ]

    def __init__(self, download_dir: str = "data"):
        config = DigitalConfig(download_dir=download_dir)
        downloaded_files = download_datasets(config.download_dir)
        self.latest_maps, self.timeseries = merge_datasets(downloaded_files)

        # Named attributes for the latest-year GeoDataFrames
        self.internet_users: gpd.GeoDataFrame = self.latest_maps.get("internet_users", gpd.GeoDataFrame())
        self.mobile_subscriptions: gpd.GeoDataFrame = self.latest_maps.get("mobile_subscriptions", gpd.GeoDataFrame())
        self.broadband_subscriptions: gpd.GeoDataFrame = self.latest_maps.get("broadband_subscriptions", gpd.GeoDataFrame())
        self.secure_servers: gpd.GeoDataFrame = self.latest_maps.get("secure_servers", gpd.GeoDataFrame())
        self.ict_exports: gpd.GeoDataFrame = self.latest_maps.get("ict_exports", gpd.GeoDataFrame())

    def list_available_maps(self) -> dict:
        """Returns all latest-year GeoDataFrames as a labelled dictionary."""
        return {
            INDICATOR_LABELS["internet_users"]: self.internet_users,
            INDICATOR_LABELS["mobile_subscriptions"]: self.mobile_subscriptions,
            INDICATOR_LABELS["broadband_subscriptions"]: self.broadband_subscriptions,
            INDICATOR_LABELS["secure_servers"]: self.secure_servers,
            INDICATOR_LABELS["ict_exports"]: self.ict_exports,
        }

    def list_timeseries(self) -> dict:
        """Returns all time-series DataFrames as a labelled dictionary."""
        return {
            INDICATOR_LABELS[key]: self.timeseries[key]
            for key in self.INDICATOR_KEYS
            if key in self.timeseries
        }

    def get_combined_latest(self) -> pd.DataFrame:
        """
        Returns a single DataFrame with the latest value for all indicators
        per country. Used for the country comparison view.
        """
        frames = []
        for key in self.INDICATOR_KEYS:
            gdf = self.latest_maps.get(key)
            if gdf is None or gdf.empty:
                continue
            df = pd.DataFrame(gdf.drop(columns=["geometry"], errors="ignore"))
            # Natural Earth country name is always present; OWID country name may also exist
            keep_cols = ["country", "iso_a3", "region", "value", "indicator_label"]
            available = [c for c in keep_cols if c in df.columns]
            df = df[available].dropna(subset=["value"])
            frames.append(df)
        if not frames:
            return pd.DataFrame()
        return pd.concat(frames, ignore_index=True)
