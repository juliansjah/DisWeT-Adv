import pandas as pd
import logging
import pytest
from diswet.core.diswet_engine import DisWeTEngine, DisWeTConfig, DisWeTError
from diswet.core.models import HourlyEnergyResult


def test_estimate_intervention_impact():
    # Need enough data for validation (>=100 points pre and post)
    idx = pd.date_range("2020-01-01", periods=240, freq="h")
    intervention_date = idx[120]
    
    data = pd.DataFrame({
        "kWh_mean": [10.0 + (i%2 - 0.5)*0.02 for i in range(120)] + [8.0 + (i%2 - 0.5)*0.02 for i in range(120)], # 20% reduction with variation
        "kWh_std": [0.1]*240
    }, index=idx)
    
    hourly = HourlyEnergyResult(data)
    
    config = DisWeTConfig(
        intervention_date=intervention_date,
        results_dir=None
    )
    engine = DisWeTEngine(config, logging.getLogger("test"))
    
    impact = engine.estimate_intervention_impact(hourly)
    
    assert abs(impact.reduction_ratio - 0.2) < 1e-6
    assert impact.pre_mean == 10.0
    assert impact.post_mean == 8.0
    
    # Check new statistical fields
    assert impact.p_value <= 1.0
    assert isinstance(impact.is_significant, bool)
    assert impact.test_type in ["Independent t-test", "Mann-Whitney U"]
    assert impact.co2_avoided_kg >= 0
    assert impact.cost_savings >= 0

def test_impact_insufficient_data():
    """Test that impact estimation fails gracefully with insufficient data."""
    # Only 50 points total
    idx = pd.date_range("2020-01-01", periods=50, freq="h")
    intervention_date = idx[25]
    
    data = pd.DataFrame({
        "kWh_mean": [10.0] * 50,
        "kWh_std": [0.1] * 50
    }, index=idx)
    
    hourly = HourlyEnergyResult(data)
    
    config = DisWeTConfig(
        intervention_date=intervention_date,
        results_dir=None
    )
    engine = DisWeTEngine(config, logging.getLogger("test"))
    
    with pytest.raises(DisWeTError, match="Insufficient data"):
        engine.estimate_intervention_impact(hourly)

def test_impact_negative_savings():
    """Test that system handles increase in consumption (negative savings)."""
    idx = pd.date_range("2020-01-01", periods=240, freq="h")
    intervention_date = idx[120]
    
    # Post-upgrade consumption INCREASES by 20%
    data = pd.DataFrame({
        "kWh_mean": [10.0] * 120 + [12.0] * 120,
        "kWh_std": [0.1] * 240
    }, index=idx)
    
    hourly = HourlyEnergyResult(data)
    
    config = DisWeTConfig(
        intervention_date=intervention_date,
        results_dir=None
    )
    engine = DisWeTEngine(config, logging.getLogger("test"))
    
    impact = engine.estimate_intervention_impact(hourly)
    
    # Reduction ratio = 1 - (Post/Pre) = 1 - 1.2 = -0.2
    assert abs(impact.reduction_ratio - (-0.2)) < 1e-6
    assert impact.co2_avoided_kg < 0
    assert impact.cost_savings < 0
    assert impact.is_significant  # Should still be significant change

def test_impact_zero_variance():
    """Test impact estimation with perfectly constant data (zero variance)."""
    idx = pd.date_range("2020-01-01", periods=240, freq="h")
    intervention_date = idx[120]
    
    data = pd.DataFrame({
        "kWh_mean": [10.0] * 240,
        "kWh_std": [0.0] * 240
    }, index=idx)
    
    hourly = HourlyEnergyResult(data)
    config = DisWeTConfig(intervention_date=intervention_date, results_dir=None)
    engine = DisWeTEngine(config, logging.getLogger("test"))
    
    impact = engine.estimate_intervention_impact(hourly)
    
    assert impact.reduction_ratio == 0.0
    # Zero variance usually triggers warnings in t-test or p=1.0 or nan
    # DisWeT Engine uses Welch's t-test (equal_var=False)
    # If variance is 0, t-test might warn or return nan/0. 
    # But pre vs post means are identical (10.0 vs 10.0), so p-value should be 1.0
    assert impact.p_value > 0.99
    assert not impact.is_significant
