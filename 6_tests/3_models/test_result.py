import pandas as pd
from diswet.core.models import DisWeTResult, HourlyEnergyResult, InterventionImpact


def test_result_to_dict():
    idx = pd.date_range("2020-01-01", periods=3, freq="h", tz="UTC")
    data = pd.DataFrame({
        "kWh_mean": [1, 2, 3],
        "kWh_std": [0.1, 0.1, 0.1]
    }, index=idx)

    result = DisWeTResult(
        hourly_energy=HourlyEnergyResult(data),
        impact=InterventionImpact(0.2, 10.0, 8.0),
    )

    d = result.to_dict()
    assert "hourly_energy" in d
    assert "impact" in d
    
    # Check impact dict structure
    imp = d["impact"]
    assert "p_value" in imp
    assert "is_significant" in imp
    assert "test_type" in imp
