import pytest
import geopandas as gpd

from app.data_handler import download_datasets, merge_datasets

EXPECTED_KEYS = [
    "internet_users",
    "mobile_subscriptions",
    "broadband_subscriptions",
    "secure_servers",
    "ict_exports",
]


@pytest.fixture(scope="module")
def merged():
    downloaded = download_datasets()
    return merge_datasets(downloaded)


def test_all_keys_present(merged):
    """All expected dataset keys are returned after merging."""
    for key in EXPECTED_KEYS:
        assert key in merged, f"Missing key after merge: {key}"


def test_results_are_geodataframes(merged):
    """Each result is a GeoDataFrame."""
    for key in EXPECTED_KEYS:
        assert isinstance(merged[key], gpd.GeoDataFrame), f"{key} is not a GeoDataFrame"


def test_geometry_column_present(merged):
    """Each GeoDataFrame has a geometry column."""
    for key in EXPECTED_KEYS:
        assert "geometry" in merged[key].columns, f"{key} is missing geometry column"


def test_row_count_reasonable(merged):
    """Each GeoDataFrame has at least 100 rows (Natural Earth 110m has 177 countries)."""
    for key in EXPECTED_KEYS:
        gdf = merged[key]
        assert len(gdf) >= 100, f"{key} has unexpectedly few rows: {len(gdf)}"


def test_value_column_present(merged):
    """Each GeoDataFrame has a 'value' column from the merge."""
    for key in EXPECTED_KEYS:
        assert "value" in merged[key].columns, f"{key} is missing 'value' column"


def test_at_least_some_non_null_values(merged):
    """Each merged GeoDataFrame has at least 50 non-null values (data coverage check)."""
    for key in EXPECTED_KEYS:
        n_valid = merged[key]["value"].notna().sum()
        assert n_valid >= 50, f"{key} has fewer than 50 non-null values: {n_valid}"
