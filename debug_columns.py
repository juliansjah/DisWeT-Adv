
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).parent.absolute()
weather_path = BASE_DIR / "Input Data Cuaca 2006_2025.xlsx"

print(f"Reading {weather_path}...")
df = pd.read_excel(weather_path, nrows=5)
print("Raw Columns:", [repr(c) for c in df.columns])

if 'T2M' in df.columns:
    print("'T2M' found exactly.")
else:
    print("'T2M' NOT found exactly.")
    # Find close matches
    for col in df.columns:
        if 'T2M' in str(col):
            print(f"Found partial match: {repr(col)}")
