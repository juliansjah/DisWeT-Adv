import argparse
import sys
import os
import pandas as pd
import numpy as np
from pathlib import Path

# Add project root to path to allow imports
project_root = Path(__file__).parent.absolute()
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from diswet.io.readers import load_weather_data
except ImportError:
    print("CRITICAL: Could not import diswet modules. Please check installation.")
    sys.exit(1)

def fix_weather_data(file_path: str, output_path: str = None):
    """
    Memperbaiki data cuaca secara otomatis:
    1. Memastikan format kolom DisWeT (YEAR, MO, DY, HR).
    2. Menghapus nilai fisik tidak wajar (<-50C atau >60C).
    3. Menginterpolasi gap data (missing values).
    """
    print(f"Starting Auto-Fix for: {file_path}")
    path = Path(file_path)
    
    if not path.exists():
        print(f"Error: File '{file_path}' not found.")
        return

    try:
        # 1. Load Data
        print("Loading data with DisWeT robust loader...")
        try:
            df = load_weather_data(path)
            print("Data loaded successfully.")
        except Exception as e:
            print(f"Failed to load data: {e}")
            return

        print(f"Data Shape: {df.shape}")

        # 2. Handle Datetime Index (DisWeT Format)
        required_date_cols = ['YEAR', 'MO', 'DY', 'HR']
        missing_date_cols = [col for col in required_date_cols if col not in df.columns]
        
        if not missing_date_cols:
             print("DisWeT date columns present.")
        else:
             print(f"Warning: DisWeT date columns missing: {missing_date_cols}")
             if isinstance(df.index, pd.DatetimeIndex):
                 print("Regenerating DisWeT columns from DatetimeIndex...")
                 df['YEAR'] = df.index.year
                 df['MO'] = df.index.month
                 df['DY'] = df.index.day
                 df['HR'] = df.index.hour
             else:
                 print("Error: Index is not DatetimeIndex, cannot regenerate columns.")

        # 3. Clean Invalid Values (Physical Range Check)
        # Consistent with DisWeT Engine: -50C to +60C
        MIN_PHYSICAL = -50
        MAX_PHYSICAL = 60
        
        # Also handle specific error codes like -999, -9999
        invalid_mask = (df['T2M'] < MIN_PHYSICAL) | (df['T2M'] > MAX_PHYSICAL) | (df['T2M'].isin([-999, -9999]))
        n_invalid = invalid_mask.sum()
        
        if n_invalid > 0:
            print(f"Found {n_invalid} invalid/missing values (outside {MIN_PHYSICAL}C to {MAX_PHYSICAL}C). Replacing with NaN...")
            df.loc[invalid_mask, 'T2M'] = np.nan
        else:
            print("No physically invalid values found.")

        # 4. Interpolate Gaps
        if df['T2M'].isna().sum() > 0:
            print("Interpolating missing values (Linear method)...")
            # Limit interpolation to reasonable gap (e.g., 24 hours) to avoid huge straight lines
            # But for "fixing" we generally want a complete dataset, so we interpolate all.
            df['T2M'] = df['T2M'].interpolate(method='linear', limit_direction='both')
            print("Interpolation complete.")
        
        # 5. Save Fixed File
        if output_path is None:
            base_name, ext = os.path.splitext(file_path)
            output_path = f"{base_name}_Fixed{ext}"
        
        print(f"Saving fixed data to: {output_path}")
        if str(output_path).endswith(('.xls', '.xlsx')):
            df.to_excel(output_path, index=False)
        else:
            df.to_csv(output_path, index=False)
            
        print("SUCCESS: Data fixed and saved.")
        print("You can now use this fixed file for analysis.")

    except Exception as e:
        print(f"CRITICAL ERROR during fix: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Weather Data Auto-Fix Tool")
    parser.add_argument("file", help="Path to input weather data file")
    parser.add_argument("--out", help="Path to output fixed file (optional)", default=None)
    
    args = parser.parse_args()
    
    fix_weather_data(args.file, args.out)
