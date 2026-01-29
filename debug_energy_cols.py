
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).parent.absolute()
energy_path = BASE_DIR / "Input Data Konsumsi 2006_2025.xlsx"

print(f"Reading {energy_path}...")
try:
    df = pd.read_excel(energy_path, nrows=5)
    print("Raw Columns:", [repr(c) for c in df.columns])
    
    # Check for 'Tahun'
    if 'Tahun' in df.columns:
        print("'Tahun' found exactly.")
    else:
        print("'Tahun' NOT found exactly.")
        for col in df.columns:
            if isinstance(col, str) and 'Tahun' in col:
                print(f"Found partial match: {repr(col)}")
                
except Exception as e:
    print(f"Error: {e}")
