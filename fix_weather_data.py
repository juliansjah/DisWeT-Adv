import pandas as pd
import numpy as np
import sys
import os
from pathlib import Path

# Try to import shared loader
try:
    from diswet.io.readers import load_weather_data
except ImportError:
    if str(Path(__file__).parent.absolute()) not in sys.path:
        sys.path.insert(0, str(Path(__file__).parent.absolute()))
    from diswet.io.readers import load_weather_data

def fix_weather_data(file_path):
    print(f"Starting Auto-Fix for: {file_path}")
    
    try:
        # Load Data using shared reader
        print("Attempting to load with DisWeT robust loader...")
        try:
            df = load_weather_data(file_path)
            print("Loaded successfully with standard loader.")
        except Exception as e:
            print(f"Standard loader failed ({e}). Aborting.")
            return

        print(f"Data Shape: {df.shape}")

        # 2. Handle Datetime Index (DisWeT Format)
        # If loaded via load_weather_data, index is already datetime.
        # But we want to ensure YEAR, MO, DY, HR exist for the output file format if possible.
        required_date_cols = ['YEAR', 'MO', 'DY', 'HR']
        missing_date_cols = [col for col in required_date_cols if col not in df.columns]
        
        if not missing_date_cols:
             print("DisWeT date columns present.")
        else:
             print(f"Warning: DisWeT date columns missing: {missing_date_cols}")
             # If we have a datetime index, we could potentially regenerate them?
             if isinstance(df.index, pd.DatetimeIndex):
                 print("Regenerating DisWeT columns from DatetimeIndex...")
                 df['YEAR'] = df.index.year
                 df['MO'] = df.index.month
                 df['DY'] = df.index.day
                 df['HR'] = df.index.hour

        # 3. Clean Invalid Values (Physical Range Check)
        # Define valid range: -50C to +60C
        # Also handle specific error codes like -999, -9999
        invalid_mask = (df['T2M'] < -50) | (df['T2M'] > 60) | (df['T2M'] == -999)
        n_invalid = invalid_mask.sum()
        
        if n_invalid > 0:
            print(f"Found {n_invalid} invalid/missing values (e.g. -999). Replacing with NaN...")
            df.loc[invalid_mask, 'T2M'] = np.nan
        else:
            print("No physically invalid values found.")

        # 4. Interpolate Gaps
        # Use linear interpolation for continuity
        if df['T2M'].isna().sum() > 0:
            print("Interpolating missing values (Linear method)...")
            df['T2M'] = df['T2M'].interpolate(method='linear', limit_direction='both')
            print("Interpolation complete.")
        
        # 5. Save Fixed File
        base_name, ext = os.path.splitext(file_path)
        output_path = f"{base_name}_Fixed{ext}"
        
        print(f"Saving fixed data to: {output_path}")
        if ext == '.xlsx':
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
    if len(sys.argv) < 2:
        print("Usage: python3 fix_weather_data.py <weather_file.xlsx>")
    else:
        fix_weather_data(sys.argv[1])
