
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).parent.absolute()
energy_path = BASE_DIR / "Input Data Konsumsi 2006_2025.xlsx"

print(f"Inspecting sheets in {energy_path}...")
xl = pd.ExcelFile(energy_path)
print(f"Sheet names: {xl.sheet_names}")

for sheet in xl.sheet_names:
    print(f"\n--- Sheet: {sheet} ---")
    try:
        df = pd.read_excel(energy_path, sheet_name=sheet, nrows=1)
        print(f"Columns: {list(df.columns)}")
    except Exception as e:
        print(f"Error reading sheet '{sheet}': {e}")
