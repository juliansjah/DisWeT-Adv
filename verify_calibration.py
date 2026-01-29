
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

if energy_path.exists():
    print(f"Reading {energy_path}...")
    energy_df = pd.read_excel(energy_path)
    # Check if valid
    if 'Tahun' not in energy_df.columns and 'YEAR' in energy_df.columns:
         print(f"WARNING: {energy_path} appears invalid (weather file?).")
         if fallback_path.exists():
             print(f"Switching to {fallback_path}...")
             energy_df = pd.read_excel(fallback_path)
         else:
             raise ValueError("No valid energy data found.")
elif fallback_path.exists():
    print(f"Reading {fallback_path}...")
    energy_df = pd.read_excel(fallback_path)
else:
    raise FileNotFoundError("Could not find energy input file.")

energy_df['day'] = 1
energy_df['datetime'] = pd.to_datetime(
    energy_df[['Tahun', 'MO', 'day']].rename(columns={'Tahun': 'year', 'MO': 'month'})
)
energy_df.set_index('datetime', inplace=True)
if 'kWh PLN' in energy_df.columns:
    energy_df.rename(columns={'kWh PLN': 'kWh'}, inplace=True)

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
