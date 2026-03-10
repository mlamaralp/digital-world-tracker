from app.data_handler import download_datasets
from app.class_digital_data import DigitalData

files = download_datasets()
print(files)

data = DigitalData()
maps = data.list_available_maps()

for name, gdf in maps.items():
    print(name, "->", len(gdf), "rows")
