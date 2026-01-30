
import pandas as pd
from pathlib import Path
import sys
import numpy as np

# Load results
results_dir = Path("results_analysis")
hourly_path = results_dir / "hourly_energy.csv"

if not hourly_path.exists():
    print("Run analysis first!")
    sys.exit(1)

print("Loading hourly results...")
hourly_df = pd.read_csv(hourly_path, parse_dates=[0], index_col=0)

# Load original input
print("Loading original monthly input...")
energy_path = Path("Input Data Konsumsi 2006_2025.xlsx")
fallback_path = Path("Input_Data_Konsumsi_CORRECTED.xlsx")

# Use shared loader
try:
    from diswet.io.readers import load_energy_data
except ImportError:
    # If package is not installed, try to add current dir to path
    if str(Path(__file__).parent.absolute()) not in sys.path:
        sys.path.insert(0, str(Path(__file__).parent.absolute()))
    from diswet.io.readers import load_energy_data

target_path = energy_path
if not energy_path.exists() and fallback_path.exists():
    target_path = fallback_path
    print(f"Using fallback energy file: {target_path}...")

try:
    energy_df = load_energy_data(target_path)
except Exception as e:
    print(f"Error loading energy data: {e}")
    sys.exit(1)

# Aggregate hourly to monthly
print("Aggregating hourly to monthly...")
hourly_df['month'] = hourly_df.index.to_period("M")
monthly_agg = hourly_df.groupby('month')['kWh_mean'].sum()
monthly_agg.index = monthly_agg.index.to_timestamp()

# Compare
print("\n--- Calibration/Consistency Check ---")
merged = pd.merge(energy_df, monthly_agg.rename("kWh_simulated"), left_index=True, right_index=True)
merged['diff'] = merged['kWh_simulated'] - merged['kWh']
merged['error_pct'] = (merged['diff'] / merged['kWh']) * 100

print(merged[['kWh', 'kWh_simulated', 'diff', 'error_pct']].describe())

rmse = np.sqrt((merged['diff'] ** 2).mean())
print(f"\nRMSE (Monthly Aggregation): {rmse:.2f} kWh")
print(f"Mean Error %: {merged['error_pct'].mean():.4f}%")
print(f"Max Error %: {merged['error_pct'].max():.4f}%")
print(f"Min Error %: {merged['error_pct'].min():.4f}%")

if abs(merged['error_pct'].mean()) > 1.0:
    print("\nWARNING: Significant bias detected!")
else:
    print("\nSUCCESS: Downscaling preserves monthly totals well.")
