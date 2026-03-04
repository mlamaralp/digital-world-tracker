import os
import zipfile
import requests

DATA_DIR = "data"

OWID_FILES = {
    "internet_users": "share-of-individuals-using-the-internet.csv",
    "mobile_subscriptions": "mobile-cellular-subscriptions-per-100-people.csv",
    "broadband_subscriptions": "broadband-penetration-by-country.csv",
}

NATURAL_EARTH_URL = (
    "https://naciscdn.org/naturalearth/110m/cultural/ne_110m_admin_0_countries.zip"
)


def download_datasets(data_dir: str = DATA_DIR) -> dict:
    """
    Locates the three OWID CSVs and downloads the Natural Earth shapefile.
    Returns a dictionary mapping dataset names to local file paths.
    """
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
    """Downloads and extracts the Natural Earth 110m shapefile."""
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
