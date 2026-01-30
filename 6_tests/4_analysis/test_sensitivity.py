
import pandas as pd
import pytest
from unittest.mock import MagicMock
from diswet.core.models import DisWeTResult, HourlyEnergyResult, InterventionImpact
from diswet.analysis.sensitivity import SensitivityAnalyzer, SensitivityResult

def test_sensitivity_run():
    # Setup Mock Data
    weather = pd.DataFrame({
        "T2M": [25.0, 26.0, 27.0],
        "RH2M": [60.0, 65.0, 70.0]
    }, index=pd.date_range("2020-01-01", periods=3, freq="h"))
    
    energy = pd.DataFrame({
        "kWh": [100.0]
    }, index=pd.period_range("2020-01", periods=1, freq="M"))
    
    # Mock Engine
    mock_engine = MagicMock()
    
    # Mock Baseline Result
    baseline_result = DisWeTResult(
        hourly_energy=HourlyEnergyResult(
            data=pd.DataFrame({"kWh_mean": [1.0, 1.0, 1.0], "kWh_std": [0.1, 0.1, 0.1]}, index=weather.index),
            calibration_factors=pd.Series([1.0], index=energy.index),
            temperature_mean=26.0
        ),
        impact=InterventionImpact(0.5, 10.0, 5.0) # 50% reduction
    )
    
    # Mock Perturbed Result (e.g. higher consumption -> lower reduction)
    perturbed_result = DisWeTResult(
        hourly_energy=HourlyEnergyResult(
            data=pd.DataFrame({"kWh_mean": [1.2, 1.2, 1.2], "kWh_std": [0.1, 0.1, 0.1]}, index=weather.index),
            calibration_factors=pd.Series([1.0], index=energy.index),
            temperature_mean=26.0
        ),
        impact=InterventionImpact(0.4, 10.0, 6.0) # 40% reduction
    )
    
    # Configure mock
    # When baseline_result is provided, engine.run is called ONLY ONCE for the perturbed case.
    # So the side_effect should return the perturbed_result immediately.
    mock_engine.run.side_effect = [perturbed_result]
    
    analyzer = SensitivityAnalyzer(mock_engine)
    
    # Test 1: Run with baseline provided
    result = analyzer.run(weather, energy, parameter="T2M", delta=1.0, baseline_result=baseline_result)
    
    assert isinstance(result, SensitivityResult)
    assert result.parameter == "T2M"
    assert result.delta == 1.0
    assert result.baseline_reduction == 0.5
    assert result.perturbed_reduction == 0.4
    # Change = (0.4 - 0.5) / 0.5 = -0.2 = -20%
    assert abs(result.change_pct + 20.0) < 1e-6

def test_tornado_analysis():
    # Setup Mock Data
    weather = pd.DataFrame({
        "T2M": [25.0] * 24,
        "RH2M": [60.0] * 24
    }, index=pd.date_range("2020-01-01", periods=24, freq="h"))
    
    energy = pd.DataFrame({
        "kWh": [100.0]
    }, index=pd.period_range("2020-01", periods=1, freq="M"))
    
    mock_engine = MagicMock()
    
    baseline_result = DisWeTResult(
        hourly_energy=HourlyEnergyResult(
            data=pd.DataFrame({"kWh_mean": [1.0]*24, "kWh_std": [0.1]*24}, index=weather.index),
            calibration_factors=pd.Series([1.0], index=energy.index),
            temperature_mean=25.0
        ),
        impact=InterventionImpact(0.5, 10.0, 5.0)
    )
    
    # Mock engine.run to return a result with modified impact
    def side_effect(*args, **kwargs):
        # In run_tornado_analysis, suppress_warnings is True
        # args[0] is weather. We can check if T2M changed.
        w = args[0]
        if w["T2M"].iloc[0] > 25.0: # T2M increased
            return DisWeTResult(
                hourly_energy=HourlyEnergyResult(pd.DataFrame({"kWh_mean": [0]*24, "kWh_std": [0]*24}, index=weather.index)),
                impact=InterventionImpact(0.4, 10.0, 6.0) # Lower reduction
            )
        elif w["RH2M"].iloc[0] > 60.0: # RH2M increased
             return DisWeTResult(
                hourly_energy=HourlyEnergyResult(pd.DataFrame({"kWh_mean": [0]*24, "kWh_std": [0]*24}, index=weather.index)),
                impact=InterventionImpact(0.45, 10.0, 5.5) # Slightly lower reduction
            )
        return baseline_result

    mock_engine.run.side_effect = side_effect
    
    analyzer = SensitivityAnalyzer(mock_engine)
    
    param_deltas = {"T2M": 1.0, "RH2M": 5.0}
    
    results = analyzer.run_tornado_analysis(weather, energy, param_deltas, baseline_result=baseline_result)
    
    assert len(results) == 2
    # Results are list of tuples (param, delta, change_pct)
    # T2M: (0.4 - 0.5)/0.5 = -20%
    # RH2M: (0.45 - 0.5)/0.5 = -10%
    
    t2m_res = next(r for r in results if r[0] == "T2M")
    rh2m_res = next(r for r in results if r[0] == "RH2M")
    
    assert abs(t2m_res[2] + 20.0) < 1e-6
    assert abs(rh2m_res[2] + 10.0) < 1e-6
