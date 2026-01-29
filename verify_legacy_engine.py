
import sys
import importlib.util
from pathlib import Path
import pandas as pd
import numpy as np
import logging

# Ensure project root is in sys.path to allow 'diswet' imports
project_root = Path(__file__).parent.absolute()
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

def load_module_from_path(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

def verify_engine():
    print("Loading 1. core/diswet_engine.py...")
    engine_path = project_root / "1. core" / "diswet_engine.py"
    
    try:
        legacy_engine = load_module_from_path("legacy_diswet_engine", engine_path)
    except ImportError as e:
        print(f"Failed to load module: {e}")
        return

    print("Module loaded successfully.")

    # Create dummy data
    print("Creating dummy data...")
    idx_weather = pd.date_range("2020-01-01", "2020-01-31 23:00", freq="h")
    weather = pd.DataFrame(
        {"T2M": np.random.normal(25, 2, len(idx_weather))},
        index=idx_weather
    )

    idx_energy = pd.period_range("2020-01", "2020-01", freq="M").to_timestamp()
    energy = pd.DataFrame(
        {"kWh": [1000.0]},
        index=idx_energy
    )

    # Setup Config and Engine
    print("Initializing Engine...")
    config = legacy_engine.DisWeTConfig(
        intervention_date=pd.Timestamp("2020-01-15"),
        results_dir=Path("."),
        monte_carlo_iter=10  # Low iter for speed
    )
    
    logger = logging.getLogger("test")
    logging.basicConfig(level=logging.INFO)
    
    engine = legacy_engine.DisWeTEngine(config, logger)

    # Run Downscaling
    print("Running downscale_energy...")
    try:
        result = engine.downscale_energy(energy, weather)
        print("Downscaling successful.")
        print("Result Index Type:", type(result.data.index))
        
        if not isinstance(result.data.index, pd.DatetimeIndex):
            print("ERROR: Result index is NOT DatetimeIndex!")
            sys.exit(1)
        else:
            print("SUCCESS: Result index is DatetimeIndex.")
            
    except Exception as e:
        print(f"ERROR during downscaling: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    verify_engine()
