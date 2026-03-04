import os
import requests

DATA_DIR = "data"

OWID_FILES = {
    "internet_users": "share-of-individuals-using-the-internet.csv",
    "mobile_subscriptions": "mobile-cellular-subscriptions-per-100-people.csv",
    "broadband_subscriptions": "broadband-penetration-by-country.csv",
}


def download_datasets(data_dir: str = DATA_DIR) -> dict:
    """
    Locates the three OWID CSVs in data_dir.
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
    return result
