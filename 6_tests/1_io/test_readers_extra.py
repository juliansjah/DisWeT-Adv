
import pytest
import pandas as pd
import numpy as np
from pathlib import Path
from unittest.mock import MagicMock, patch
from diswet.io.readers import (
    _validate_frequency, 
    _safe_to_int, 
    load_weather_data, 
    load_energy_data,
    read_weather_csv,
    read_energy_csv
)

def test_safe_to_int():
    assert _safe_to_int(5) == 5
    assert _safe_to_int("5") == 5
    assert _safe_to_int(5.7) == 5
    assert _safe_to_int("invalid") == 0
    assert _safe_to_int(None) == 0

def test_validate_frequency_too_few_points():
    # Should not raise error for small df
    df = pd.DataFrame({"val": [1, 2]}, index=pd.to_datetime(["2020-01-01", "2020-01-02"]))
    _validate_frequency(df, "H", "Test")

def test_validate_frequency_inference_fallback():
    # Create irregular index that infer_freq might fail on, but has consistent diff
    # actually pandas infer_freq is quite good. 
    # Let's mock pd.infer_freq to return None
    df = pd.DataFrame(
        {"val": [1, 2, 3]}, 
        index=pd.to_datetime(["2020-01-01 00:00", "2020-01-01 01:00", "2020-01-01 02:00"])
    )
    
    with patch("pandas.infer_freq", return_value=None):
        # Should pass because diff is 1 hour
        _validate_frequency(df, "H", "Test")

def test_validate_frequency_mismatch():
    df = pd.DataFrame(
        {"val": [1, 2, 3]}, 
        index=pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-03"])
    )
    # Expected H but got D
    with pytest.raises(ValueError, match="frequency mismatch"):
        _validate_frequency(df, "H", "Test")

def test_load_weather_data_fallback_csv(tmp_path):
    # Test loading a "standard" CSV that isn't DisWeT format
    p = tmp_path / "std_weather.csv"
    df = pd.DataFrame({
        "T2M": [25.0, 26.0, 27.0]
    }, index=pd.date_range("2020-01-01", periods=3, freq="h"))
    df.to_csv(p)
    
    loaded = load_weather_data(p)
    assert len(loaded) == 3
    assert "T2M" in loaded.columns
    assert isinstance(loaded.index, pd.DatetimeIndex)

def test_load_weather_data_missing_file():
    with pytest.raises(FileNotFoundError):
        load_weather_data("non_existent_file.csv")

def test_load_energy_data_missing_file():
    with pytest.raises(FileNotFoundError):
        load_energy_data("non_existent_file.csv")

def test_read_weather_csv_strict_missing():
    with pytest.raises(FileNotFoundError):
        read_weather_csv(Path("non_existent.csv"))

def test_read_energy_csv_strict_missing():
    with pytest.raises(FileNotFoundError):
        read_energy_csv(Path("non_existent.csv"))

def test_load_energy_data_fallback(tmp_path):
    # Standard format energy file
    p = tmp_path / "std_energy.csv"
    df = pd.DataFrame({
        "kWh": [100.0, 200.0]
    }, index=pd.date_range("2020-01-01", periods=2, freq="MS"))
    df.to_csv(p)
    
    loaded = load_energy_data(p)
    assert len(loaded) == 2
    assert "kWh" in loaded.columns

