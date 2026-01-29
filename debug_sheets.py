
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).parent.absolute()
weather_path = BASE_DIR / "Input Data Cuaca 2006_2025.xlsx"

print(f"Inspecting sheets in {weather_path}...")
xl = pd.ExcelFile(weather_path)
print(f"Sheet names: {xl.sheet_names}")

for sheet in xl.sheet_names:
    print(f"\n--- Sheet: {sheet} ---")
    df = pd.read_excel(weather_path, sheet_name=sheet, nrows=1)
    print(f"Columns: {list(df.columns)}")
