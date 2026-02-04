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

    # Check that variance is not explosive (std < mean for this simple case)
    assert (hourly.data["kWh_std"] < hourly.data["kWh_mean"]).all()

    # Check correlation: Higher T2M should generally lead to higher Energy (based on temp_effect formula)
    # The formula is: temp_effect = 0.02 * (T2M - T_mean)
    # So correlation should be positive
    corr = hourly.data["kWh_mean"].corr(weather["T2M"])
    assert corr > 0.9  # Should be very high since noise is small relative to signal

def test_monte_carlo_stability():
    """Test that multiple runs produce similar results (stability check)."""
    # Setup weather (hourly)
    idx_weather = pd.date_range("2020-01-01", periods=100, freq="h") 
    weather = pd.DataFrame({
        "T2M": [25.0] * 100,
    }, index=idx_weather)
    
    # Setup energy (monthly)
    idx_energy = pd.DatetimeIndex(["2020-01-01"])
    energy = pd.DataFrame({
        "kWh": [100.0]
    }, index=idx_energy)
    
    config = DisWeTConfig(
        intervention_date=pd.Timestamp("2020-01-15"),
        results_dir=None,
        monte_carlo_iter=500  # Decent number for stability
    )
    engine = DisWeTEngine(config, logging.getLogger("test"))
    
    run1 = engine.downscale_energy(energy, weather)
    run2 = engine.downscale_energy(energy, weather)
    
    # Results should be very close (deterministic seed inside engine init if re-initialized, 
    # but here we re-use engine? No, engine sets seed in __init__)
    # Wait, engine sets seed in __init__. So subsequent calls to downscale_energy 
    # might use different random state if numpy global state changes?
    # DisWeT Engine sets np.random.seed(config.random_seed) in __init__.
    # So if we use the SAME engine instance, the random state advances.
    # The results should be statistically similar but not identical unless we reset seed.
    
    # Let's create two engines with same config to verify reproducibility
    engine2 = DisWeTEngine(config, logging.getLogger("test"))
    run3 = engine2.downscale_energy(energy, weather)
    
    # run1 (from engine1) and run3 (from engine2) should be IDENTICAL because seed is set in __init__
    pd.testing.assert_series_equal(run1.data["kWh_mean"], run3.data["kWh_mean"])
