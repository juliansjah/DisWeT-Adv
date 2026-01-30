from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from diswet.io.readers import read_energy_csv, read_weather_csv

# ============================ FIXTURES ============================


@pytest.fixture
def weather_valid(tmp_path: Path) -> Path:
    path = tmp_path / "weather.csv"
    idx = pd.date_range("2020-01-01", periods=48, freq="h")
    df = pd.DataFrame({"T2M": np.random.normal(25, 3, len(idx))}, index=idx)
    df.to_csv(path)
    return path


@pytest.fixture
def energy_valid(tmp_path: Path) -> Path:
    path = tmp_path / "energy.csv"
    idx = pd.period_range("2019-01", "2020-12", freq="M").to_timestamp()
    df = pd.DataFrame({"kWh": np.random.uniform(1000, 2000, len(idx))}, index=idx)
    df.to_csv(path)
    return path


# ============================ SUCCESS CASES ============================


def test_read_weather_success(weather_valid: Path):
    df = read_weather_csv(weather_valid)
    assert "T2M" in df.columns
    assert isinstance(df.index, pd.DatetimeIndex)


def test_read_energy_success(energy_valid: Path):
    df = read_energy_csv(energy_valid)
    assert "kWh" in df.columns
    assert isinstance(df.index, pd.DatetimeIndex)


# ============================ EDGE CASES ============================


def test_weather_missing_required_column(tmp_path: Path):
    path = tmp_path / "weather_bad.csv"
    idx = pd.date_range("2020-01-01", periods=24, freq="h")
    pd.DataFrame({"TEMP": np.zeros(24)}, index=idx).to_csv(path)

    with pytest.raises(ValueError, match="missing required columns"):
        read_weather_csv(path)


def test_energy_missing_required_column(tmp_path: Path):
    path = tmp_path / "energy_bad.csv"
    idx = pd.period_range("2020-01", "2020-06", freq="M").to_timestamp()
    pd.DataFrame({"ENERGY": np.zeros(len(idx))}, index=idx).to_csv(path)

    with pytest.raises(ValueError, match="missing required columns"):
        read_energy_csv(path)


def test_weather_duplicate_index(tmp_path: Path):
    path = tmp_path / "weather_dup.csv"
    idx = pd.date_range("2020-01-01", periods=10, freq="h")
    idx = idx.append(idx[:1])  # duplicate
    df = pd.DataFrame({"T2M": np.ones(len(idx))}, index=idx)
    df.to_csv(path)

    with pytest.raises(ValueError, match="duplicates"):
        read_weather_csv(path)


def test_weather_wrong_frequency(tmp_path: Path):
    path = tmp_path / "weather_daily.csv"
    idx = pd.date_range("2020-01-01", periods=10, freq="D")
    df = pd.DataFrame({"T2M": np.ones(len(idx))}, index=idx)
    df.to_csv(path)

    with pytest.raises(ValueError, match="frequency mismatch"):
        read_weather_csv(path)


def test_energy_wrong_frequency(tmp_path: Path):
    path = tmp_path / "energy_daily.csv"
    idx = pd.date_range("2020-01-01", periods=10, freq="D")
    df = pd.DataFrame({"kWh": np.ones(len(idx))}, index=idx)
    df.to_csv(path)

    with pytest.raises(ValueError, match="frequency mismatch"):
        read_energy_csv(path)


def test_nonexistent_file():
    with pytest.raises(FileNotFoundError):
        read_weather_csv(Path("does_not_exist.csv"))


@pytest.mark.filterwarnings("ignore:Could not infer format")
def test_index_not_datetime(tmp_path: Path):
    path = tmp_path / "weather_no_dt.csv"
    df = pd.DataFrame({"idx": [1, 2, 3], "T2M": [1, 2, 3]})
    df.to_csv(path, index=False)

    with pytest.raises(TypeError, match="DatetimeIndex"):
        read_weather_csv(path)


def test_weather_15min_frequency_rejected(tmp_path: Path):
    path = tmp_path / "weather_15min.csv"
    idx = pd.date_range(
        "2020-01-01",
        periods=96,
        freq="15min",
        tz="UTC",
    )
    df = pd.DataFrame({"T2M": np.ones(len(idx))}, index=idx)
    df.to_csv(path)

    with pytest.raises(ValueError, match="frequency mismatch"):
        read_weather_csv(path)


def test_weather_daily_frequency_rejected(tmp_path: Path):
    path = tmp_path / "weather_daily.csv"
    idx = pd.date_range(
        "2020-01-01",
        periods=10,
        freq="D",
        tz="UTC",
    )
    df = pd.DataFrame({"T2M": np.ones(len(idx))}, index=idx)
    df.to_csv(path)

    with pytest.raises(ValueError, match="frequency mismatch"):
        read_weather_csv(path)


def test_energy_daily_frequency_rejected(tmp_path: Path):
    path = tmp_path / "energy_daily.csv"
    idx = pd.date_range(
        "2020-01-01",
        periods=10,
        freq="D",
        tz="UTC",
    )
    df = pd.DataFrame({"kWh": np.ones(len(idx))}, index=idx)
    df.to_csv(path)

    with pytest.raises(ValueError, match="frequency mismatch"):
        read_energy_csv(path)


def test_energy_hourly_frequency_rejected(tmp_path: Path):
    path = tmp_path / "energy_hourly.csv"
    idx = pd.date_range(
        "2020-01-01",
        periods=48,
        freq="h",
        tz="UTC",
    )
    df = pd.DataFrame({"kWh": np.ones(len(idx))}, index=idx)
    df.to_csv(path)

    with pytest.raises(ValueError, match="frequency mismatch"):
        read_energy_csv(path)
