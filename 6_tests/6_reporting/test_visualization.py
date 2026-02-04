
import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from unittest.mock import MagicMock, patch
from diswet.core.visualization import save_results, plot_tornado_chart, _save_annual_comparison
from diswet.core.models import DisWeTResult, HourlyEnergyResult, InterventionImpact

@pytest.fixture
def mock_result():
    # Create valid dataframe for hourly energy
    dates = pd.date_range("2015-01-01", periods=24*365*2, freq="h")
    df = pd.DataFrame({
        "kWh_mean": np.random.uniform(0.5, 2.0, len(dates)),
        "kWh_std": np.random.uniform(0.05, 0.2, len(dates))
    }, index=dates)
    
    hourly = HourlyEnergyResult(
        data=df
    )
    
    impact = MagicMock(spec=InterventionImpact)
    impact.to_dict.return_value = {"reduction": 0.5}
    
    result = DisWeTResult(hourly_energy=hourly, impact=impact)
    return result

def test_save_results(tmp_path, mock_result):
    output_dir = tmp_path / "results"
    weather_df = pd.DataFrame({"T2M": np.random.uniform(20, 30, len(mock_result.hourly_energy.data))}, index=mock_result.hourly_energy.data.index)
    intervention_date = pd.Timestamp("2016-01-01")
    
    # We need to mock matplotlib to avoid actual plotting during tests (faster, no GUI needed)
    with patch("matplotlib.pyplot.savefig"), patch("matplotlib.pyplot.show"):
        save_results(mock_result, output_dir, weather_df, intervention_date)
    
    assert output_dir.exists()
    assert (output_dir / "hourly_energy.csv").exists()
    assert (output_dir / "result_summary.json").exists()
    # Check if plot directories/files would be created (though we mocked savefig, directories might be created if logic does it)
    # Actually save_results creates dirs and calls savefig. Since we mocked savefig, files won't exist.
    # But we can verify the function runs without error.

def test_plot_tornado_chart(tmp_path):
    data = [("T2M", 0.4, 0.45), ("RH", 0.4, 0.38)]
    output_path = tmp_path / "tornado.pdf"
    
    with patch("matplotlib.pyplot.savefig") as mock_save:
        plot_tornado_chart(data, output_path)
        mock_save.assert_called()

def test_save_annual_comparison(tmp_path, mock_result):
    output_dir = tmp_path / "viz"
    output_dir.mkdir()
    intervention_date = pd.Timestamp("2016-01-01")
    
    with patch("matplotlib.pyplot.savefig") as mock_save:
        _save_annual_comparison(mock_result, output_dir, intervention_date)
        mock_save.assert_called()
