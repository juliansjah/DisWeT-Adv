
import pandas as pd
import numpy as np
from diswet.io.readers import load_weather_data, load_energy_data
import tempfile
import os

def debug_csv_load():
    print("Debugging CSV Load...")
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("YEAR,MO,DY,HR,suhu_jam\n")
        f.write("2023,1,1,0,25.0\n")
        path = f.name

    try:
        print(f"Loading {path}")
        df = load_weather_data(path)
        print("Success!")
        print(df)
    except Exception as e:
        print(f"Caught exception: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if os.path.exists(path):
            os.remove(path)

if __name__ == "__main__":
    debug_csv_load()
