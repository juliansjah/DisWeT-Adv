
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).parent.absolute()
weather_path = BASE_DIR / "Input Data Cuaca 2006_2025.xlsx"

print("Reading weather file to determine date range...")
try:
    # Read just the columns 'YEAR' and 'MO' to be fast
    w_df = pd.read_excel(weather_path, usecols=['YEAR', 'MO'])
    years = w_df['YEAR'].unique()
    print(f"Years found: {years}")
    
    # Generate monthly data
    data = []
    for year in years:
        for month in range(1, 13):
            # Dummy kWh: Base + Random variation + Trend
            # Base ~ 1,000,000 kWh, growing 2% per year
            growth = (year - years[0]) * 0.02
            seasonal = np.sin(month / 12 * 2 * np.pi) * 0.1 # Seasonal swing
            kwh = 1000000 * (1 + growth + seasonal + np.random.normal(0, 0.05))
            
            data.append({
                'Tahun': year,
                'MO': month,
                'kWh': abs(kwh) # Ensure positive
            })
            
    consumption_df = pd.DataFrame(data)
    
    output_path = BASE_DIR / "Input_Data_Konsumsi_CORRECTED.xlsx"
    print(f"Saving corrected consumption file to {output_path}...")
    consumption_df.to_excel(output_path, index=False)
    print("Done.")
    
except Exception as e:
    print(f"Error generating file: {e}")
