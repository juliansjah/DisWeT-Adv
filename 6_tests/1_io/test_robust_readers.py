import pandas as pd
import pytest
from pathlib import Path
import tempfile
import os
from diswet.io.readers import (
    load_weather_data, load_energy_data,
    read_weather_csv, read_energy_csv
)

def test_load_weather_data_csv():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("timestamp,T2M,RH2M\n")
        f.write("2023-01-01 00:00:00,25.0,80.0\n")
        f.write("2023-01-01 01:00:00,24.5,82.0\n")
        f.write("2023-01-01 02:00:00,24.0,85.0\n")
        path = f.name

    try:
        df = load_weather_data(path)
        assert isinstance(df.index, pd.DatetimeIndex)
        assert "T2M" in df.columns
        assert len(df) == 3
    finally:
        os.remove(path)

def test_load_weather_data_diswet_format():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("YEAR,MO,DY,HR,suhu_jam\n")
        f.write("2023,1,1,0,25.0\n")
        f.write("2023,1,1,1,24.5\n")
        path = f.name

    try:
        df = load_weather_data(path)
        assert isinstance(df.index, pd.DatetimeIndex)
        assert "T2M" in df.columns
        assert df.index[0].year == 2023
        assert df.index[0].hour == 0
    finally:
        os.remove(path)

def test_load_weather_excel(mocker):
    # Mock read_excel
    mock_df = pd.DataFrame({
        'YEAR': [2023], 'MO': [1], 'DY': [1], 'HR': [0], 'suhu_jam': [25.0]
    })
    mocker.patch('pandas.read_excel', return_value=mock_df)
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.xlsx', delete=False) as f:
        path = f.name
        
    try:
        df = load_weather_data(path)
        assert isinstance(df.index, pd.DatetimeIndex)
        assert "T2M" in df.columns
    finally:
        os.remove(path)

def test_load_weather_other_formats():
    # Test 'date' column
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("date,T2M\n")
        f.write("2023-01-01 00:00:00,25.0\n")
        path = f.name
    try:
        df = load_weather_data(path)
        assert isinstance(df.index, pd.DatetimeIndex)
    finally:
        os.remove(path)

    # Test index parsing fallback
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write(",T2M\n") # Empty header for index
        f.write("2023-01-01 00:00:00,25.0\n")
        path = f.name
    try:
        df = load_weather_data(path)
        assert isinstance(df.index, pd.DatetimeIndex)
    finally:
        os.remove(path)

def test_load_energy_data_csv():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("timestamp,kWh\n")
        f.write("2023-01-01,1000\n")
        f.write("2023-02-01,950\n")
        path = f.name

    try:
        df = load_energy_data(path)
        assert isinstance(df.index, pd.DatetimeIndex)
        assert "kWh" in df.columns
        assert len(df) == 2
    finally:
        os.remove(path)

def test_load_energy_data_diswet_format():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("Tahun,MO,kWh PLN\n")
        f.write("2023,1,1000\n")
        f.write("2023,2,950\n")
        path = f.name

    try:
        df = load_energy_data(path)
        assert isinstance(df.index, pd.DatetimeIndex)
        assert "kWh" in df.columns
        assert df.index[0].year == 2023
        assert df.index[0].month == 1
    finally:
        os.remove(path)

def test_load_energy_excel(mocker):
    # Mock read_excel
    mock_df = pd.DataFrame({
        'Tahun': [2023], 'MO': [1], 'kWh PLN': [1000]
    })
    mocker.patch('pandas.read_excel', return_value=mock_df)
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.xlsx', delete=False) as f:
        path = f.name
        
    try:
        df = load_energy_data(path)
        assert isinstance(df.index, pd.DatetimeIndex)
        assert "kWh" in df.columns
    finally:
        os.remove(path)

def test_load_missing_file():
    with pytest.raises(FileNotFoundError):
        load_weather_data("non_existent_file.csv")
    
    with pytest.raises(FileNotFoundError):
        load_energy_data("non_existent_file.csv")

def test_validation_errors():
    # Missing columns
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("timestamp,WrongCol\n")
        f.write("2023-01-01 00:00:00,25.0\n")
        path = f.name
    try:
        with pytest.raises(ValueError, match="missing required columns"):
            load_weather_data(path)
    finally:
        os.remove(path)

    # Duplicate index
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("timestamp,T2M\n")
        f.write("2023-01-01 00:00:00,25.0\n")
        f.write("2023-01-01 00:00:00,25.0\n")
        path = f.name
    try:
        with pytest.raises(ValueError, match="contains duplicates"):
            load_weather_data(path)
    finally:
        os.remove(path)

def test_strict_readers():
    # Weather
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("timestamp,T2M\n")
        f.write("2023-01-01 00:00:00,25.0\n")
        f.write("2023-01-01 01:00:00,24.0\n") # 1h diff
        f.write("2023-01-01 02:00:00,23.0\n")
        path = f.name
    try:
        df = read_weather_csv(Path(path))
        assert len(df) == 3
    finally:
        os.remove(path)

    # Energy
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("timestamp,kWh\n")
        f.write("2023-01-01,100\n")
        f.write("2023-02-01,110\n") # Monthly diff
        f.write("2023-03-01,120\n")
        path = f.name
    try:
        df = read_energy_csv(Path(path))
        assert len(df) == 3
    finally:
        os.remove(path)

def test_frequency_validation_logic():
    # Test valid hourly
    df_hourly = pd.DataFrame(
        {'T2M': [25, 24, 23]},
        index=pd.date_range('2023-01-01', periods=3, freq='h')
    )
    from diswet.io.readers import _validate_frequency
    _validate_frequency(df_hourly, 'H', 'Test') # Should pass

    # Test invalid frequency
    df_daily = pd.DataFrame(
        {'T2M': [25, 24, 23]},
        index=pd.date_range('2023-01-01', periods=3, freq='D')
    )
    with pytest.raises(ValueError, match="frequency mismatch"):
        _validate_frequency(df_daily, 'H', 'Test')

    # Test inferred from diff (irregular but consistent)
    df_irregular = pd.DataFrame(
        {'T2M': [25, 24, 23]},
        index=pd.to_datetime(['2023-01-01 00:00', '2023-01-01 01:00', '2023-01-01 02:00'])
    )
    _validate_frequency(df_irregular, 'H', 'Test') # Should pass via diff check

