
import pytest
import sys
from unittest.mock import MagicMock, patch
from pathlib import Path
from diswet.cli import main, run_command, parse_args
from diswet.core import DisWeTEngine, DisWeTResult, HourlyEnergyResult, InterventionImpact

@pytest.fixture
def mock_engine_run():
    # Mock DisWeTEngine.run to avoid actual computation
    with patch("diswet.core.diswet_engine.DisWeTEngine.run") as mock_run:
        mock_result = MagicMock(spec=DisWeTResult)
        # Setup minimal result structure for serialization
        hourly = MagicMock(spec=HourlyEnergyResult)
        hourly.to_dict.return_value = {"kWh_mean": [], "kWh_std": []}
        
        impact = MagicMock(spec=InterventionImpact)
        impact.to_dict.return_value = {"reduction_ratio": 0.5}
        
        mock_result.hourly_energy = hourly
        mock_result.impact = impact
        mock_result.uncertainty_params = []
        mock_result.to_dict.return_value = {
            "hourly_energy": {"kWh_mean": [], "kWh_std": []},
            "impact": {"reduction_ratio": 0.5},
            "uncertainty_params": []
        }
        
        mock_run.return_value = mock_result
        yield mock_run

def test_main_run_command_success(tmp_path, mock_engine_run):
    """Test CLI main entry point with valid arguments."""
    
    # Create dummy input files
    weather_path = tmp_path / "weather.csv"
    weather_path.touch()
    energy_path = tmp_path / "energy.csv"
    energy_path.touch()
    out_path = tmp_path / "output.json"
    
    # Mock readers to avoid file parsing errors
    with patch("diswet.cli.load_weather_data") as mock_weather, \
         patch("diswet.cli.load_energy_data") as mock_energy, \
         patch("diswet.cli.write_result_to_json") as mock_write, \
         patch("sys.argv", ["diswet", "run", 
                            "--weather", str(weather_path), 
                            "--energy", str(energy_path), 
                            "--intervention-date", "2020-01-01", 
                            "--out", str(out_path)]):
        
        main()
        
        mock_weather.assert_called_once()
        mock_energy.assert_called_once()
        mock_engine_run.assert_called_once()
        mock_write.assert_called_once()

def test_run_command_direct(tmp_path, mock_engine_run):
    """Test run_command function directly."""
    weather_path = tmp_path / "weather.csv"
    energy_path = tmp_path / "energy.csv"
    out_path = tmp_path / "output.json"
    
    args = MagicMock()
    args.weather = weather_path
    args.energy = energy_path
    args.intervention_date = "2020-01-01"
    args.out = out_path
    args.mc_iter = 100
    args.verbose = True
    
    with patch("diswet.cli.load_weather_data"), \
         patch("diswet.cli.load_energy_data"), \
         patch("diswet.cli.write_result_to_json") as mock_write:
         
        run_command(args)
        
        mock_engine_run.assert_called_once()
        mock_write.assert_called_once()

def test_run_command_load_error(tmp_path):
        """Test graceful exit on load error."""
        args = MagicMock()
        args.verbose = False
        args.intervention_date = "2020-01-01"
    
        # Make sys.exit raise SystemExit so execution stops
        with patch("diswet.cli.load_weather_data", side_effect=ValueError("Load Error")), \
             patch("sys.exit", side_effect=SystemExit) as mock_exit:
            
            with pytest.raises(SystemExit):
                run_command(args)
            
            mock_exit.assert_called_with(1)

def test_main_unknown_command():
    """Test main with unknown command (simulated via parse_args mock if needed, 
    but argparse usually handles this. Here we force a condition to test logic branch)."""
    
    # Usually argparse handles invalid commands. 
    # But if we manually construct args:
    with patch("diswet.cli.parse_args") as mock_parse:
        mock_parse.return_value.command = "unknown_xyz"
        
        with pytest.raises(RuntimeError, match="Unknown command"):
            main()
