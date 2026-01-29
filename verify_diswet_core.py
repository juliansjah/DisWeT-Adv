import sys
import importlib.util
from pathlib import Path
import pandas as pd
import numpy as np
import logging
import shutil

# Ensure project root is in sys.path
project_root = Path(__file__).parent.absolute()
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

def verify_engine():
    print("Loading diswet/core/diswet_engine.py...")
    
    # Try importing as a package first
    try:
        from diswet.core import diswet_engine
        legacy_engine = diswet_engine
        print("Imported via 'from diswet.core import diswet_engine'")
    except ImportError as e:
        print(f"Standard import failed: {e}")
        # Fallback to direct file loading (might break relative imports)
        engine_path = project_root / "diswet" / "core" / "diswet_engine.py"
        spec = importlib.util.spec_from_file_location("diswet_engine", engine_path)
        legacy_engine = importlib.util.module_from_spec(spec)
        sys.modules["diswet_engine"] = legacy_engine
        spec.loader.exec_module(legacy_engine)
        print("Imported via file location")

    print("Module loaded successfully.")

    # Create dummy data
    print("Creating dummy data...")
    # 2 months data to allow impact calculation (pre/post split)
    idx_weather = pd.date_range("2020-01-01", "2020-02-29 23:00", freq="h")
    weather = pd.DataFrame(
        {"T2M": np.random.normal(25, 2, len(idx_weather))},
        index=idx_weather
    )

    idx_energy = pd.period_range("2020-01", "2020-02", freq="M").to_timestamp()
    energy = pd.DataFrame(
        {"kWh": [2000.0, 1500.0]},  # Reduction in second month
        index=idx_energy
    )

    # Output directory
    results_dir = project_root / "test_results_core"
    if results_dir.exists():
        shutil.rmtree(results_dir)

    # Setup Config and Engine
    print("Initializing Engine...")
    config = legacy_engine.DisWeTConfig(
        intervention_date=pd.Timestamp("2020-02-01"),
        results_dir=results_dir,
        monte_carlo_iter=10
    )
    
    logger = logging.getLogger("test_core")
    logging.basicConfig(level=logging.INFO)
    
    engine = legacy_engine.DisWeTEngine(config, logger)

    # Run Pipeline
    print("Running engine.run()...")
    try:
        result = engine.run(weather, energy)
        print("Pipeline execution successful.")
        
        # Verify output files
        expected_files = [
            "hourly_energy.csv",
            "impact_summary.csv",
            "hourly_energy_plot.png",
            "daily_energy_plot.png",
            "result_summary.json"
        ]
        
        print(f"Checking output files in {results_dir}...")
        all_exist = True
        for fname in expected_files:
            fpath = results_dir / fname
            if fpath.exists():
                print(f"[OK] {fname} exists ({fpath.stat().st_size} bytes)")
            else:
                print(f"[FAIL] {fname} MISSING")
                all_exist = False
        
        if all_exist:
            print("SUCCESS: All results and visualizations generated.")
        else:
            print("FAILURE: Some output files are missing.")
            sys.exit(1)
            
    except Exception as e:
        print(f"ERROR during execution: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    verify_engine()
