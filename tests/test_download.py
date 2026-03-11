import os
import pytest
import pandas as pd

from app.data_handler import download_datasets

OWID_DATASETS = [
    "internet_users",
    "mobile_subscriptions",
    "broadband_subscriptions",
]

WORLD_BANK_DATASETS = [
    "secure_servers",
    "ict_exports",
]

ALL_DATASETS = OWID_DATASETS + WORLD_BANK_DATASETS


@pytest.fixture(scope="module")
def downloaded():
    return download_datasets()


def test_all_keys_present(downloaded):
    """All expected dataset keys are returned."""
    for key in ALL_DATASETS:
        assert key in downloaded, f"Missing key: {key}"


def test_all_files_exist(downloaded):
    """Each file exists on disk."""
    for key in ALL_DATASETS:
        assert os.path.exists(downloaded[key]), f"File not found: {downloaded[key]}"


def test_all_files_not_empty(downloaded):
    """Each file has at least one byte."""
    for key in ALL_DATASETS:
        assert os.path.getsize(downloaded[key]) > 0, f"Empty file: {downloaded[key]}"


def test_owid_files_readable(downloaded):
    """OWID CSV files can be parsed by pandas without errors."""
    for key in OWID_DATASETS:
        df = pd.read_csv(downloaded[key])
        assert len(df) > 0, f"CSV loaded but has no rows: {downloaded[key]}"


def test_world_bank_files_readable(downloaded):
    """World Bank CSV files can be parsed and have expected columns."""
    for key in WORLD_BANK_DATASETS:
        df = pd.read_csv(downloaded[key])
        assert len(df) > 0, f"CSV loaded but has no rows: {downloaded[key]}"
        for col in ("country", "code", "year", "value"):
            assert col in df.columns, f"Missing column '{col}' in {key}"


def test_natural_earth_shapefile_present(downloaded):
    """The Natural Earth directory contains at least one .shp file."""
    ne_dir = downloaded["natural_earth"]
    assert os.path.isdir(ne_dir), "Natural Earth directory not found"
    shp_files = [f for f in os.listdir(ne_dir) if f.endswith(".shp")]
    assert len(shp_files) > 0, "No shapefile found in Natural Earth directory"
