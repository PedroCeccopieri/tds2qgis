"""Create datasets.json (in the folder where this script is run) pointing to the test datasets of this folder."""

import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent

datasets = [
    {"name": 'local',
     "url": str(ROOT_DIR / 'datasets' / 'netcdf_file_example.nc'),
     "style": str(ROOT_DIR / 'styles' / 'sea_level_anomaly.qml')},
    {"name": 'local2',
     "url": str(ROOT_DIR / 'datasets' / 'netcdf_file_example2.nc'),
     "style": str(ROOT_DIR / 'styles' / 'sea_level_anomaly.qml')},
]

# Writing to datasets.json
with open("datasets.json", "w") as outfile:
    json.dump(datasets, outfile, indent=4)
