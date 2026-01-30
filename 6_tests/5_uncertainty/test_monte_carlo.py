import pandas as pd
import logging
from diswet.core.diswet_engine import DisWeTEngine, DisWeTConfig


def test_downscale_energy_monte_carlo():
    # Setup weather (hourly) - Jan 2020 has 744 hours
    idx_weather = pd.date_range("2020-01-01", periods=744, freq="h") 
    weather = pd.DataFrame({
        "T2M": [25.0 + i*0.01 for i in range(744)],
    }, index=idx_weather)
    
    # Setup energy (monthly)
    idx_energy = pd.DatetimeIndex(["2020-01-01"])
    energy = pd.DataFrame({
        "kWh": [1000.0]
    }, index=idx_energy)
    
    config = DisWeTConfig(
        intervention_date=pd.Timestamp("2020-01-15"),
        results_dir=None,
        monte_carlo_iter=100
    )
    engine = DisWeTEngine(config, logging.getLogger("test"))
    
    hourly = engine.downscale_energy(energy, weather)
    
    # Check mass balance: sum(hourly) should equal monthly total
    # The engine enforces this via scaling
    assert abs(hourly.data["kWh_mean"].sum() - 1000.0) < 1e-6
    
    # Check that we have some variation (std > 0) due to noise
    assert (hourly.data["kWh_std"] > 0).any()
