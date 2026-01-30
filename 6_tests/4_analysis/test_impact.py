import pandas as pd
import logging
from diswet.core.diswet_engine import DisWeTEngine, DisWeTConfig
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
