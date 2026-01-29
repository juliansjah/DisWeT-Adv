
import sys
import subprocess
import pandas as pd
import numpy as np
from pathlib import Path

def setup_files():
    Path("temp_test").mkdir(exist_ok=True)
    
    # Weather
    idx = pd.date_range("2019-01-01", "2020-12-31 23:00", freq="h")
    df_weather = pd.DataFrame(
        {"T2M": np.random.normal(25, 5, len(idx))},
        index=idx,
    )
    df_weather.to_csv("temp_test/weather.csv")
    
    # Energy
    idx_energy = pd.period_range("2019-01", "2020-12", freq="M").to_timestamp()
    df_energy = pd.DataFrame(
        {"kWh": np.random.uniform(1000, 2000, len(idx_energy))},
        index=idx_energy,
    )
    df_energy.to_csv("temp_test/energy.csv")

def run_cli():
    cmd = [
        sys.executable,
        "-m",
        "diswet.cli",
        "run",
        "--weather", "temp_test/weather.csv",
        "--energy", "temp_test/energy.csv",
        "--intervention-date", "2020-01-01",
        "--out", "temp_test/result.json",
        "--verbose"
    ]
    
    print(f"Running command: {' '.join(cmd)}")
    
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True
    )
    
    print("STDOUT:", result.stdout)
    print("STDERR:", result.stderr)
    print("Return Code:", result.returncode)

if __name__ == "__main__":
    setup_files()
    run_cli()
