
import pandas as pd
from pathlib import Path

# Get the directory where this script is located
BASE_DIR = Path(__file__).parent.absolute()

def inspect_excel(filename):
    file_path = BASE_DIR / filename
    print(f"--- Inspecting {file_path} ---")
    try:
        df = pd.read_excel(file_path, nrows=5)
        print("Columns:", df.columns.tolist())
        print(df.head())
        print("\n")
    except Exception as e:
        print(f"Error reading {file_path}: {e}")

inspect_excel("Input Data Cuaca 2006_2025.xlsx")
inspect_excel("Input Data Konsumsi 2006_2025.xlsx")
