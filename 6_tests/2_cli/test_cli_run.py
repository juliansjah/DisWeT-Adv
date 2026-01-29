import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

# ============================ HELPERS ============================


def write_weather_csv(path: Path) -> None:
    idx = pd.date_range("2019-01-01", "2020-12-31 23:00", freq="h")
    df = pd.DataFrame(
        {"T2M": np.random.normal(25, 5, len(idx))},
        index=idx,
    )
    df.to_csv(path)


def write_energy_csv(path: Path) -> None:
    idx = pd.period_range("2019-01", "2020-12", freq="M").to_timestamp()
    
    # Ensure post-intervention (2020) is lower than pre (2019)
    # to satisfy reduction_ratio in [0, 1] validation
    values = []
    for ts in idx:
        if ts.year < 2020:
            values.append(np.random.uniform(2000, 2500))
        else:
            values.append(np.random.uniform(1000, 1500))

    df = pd.DataFrame(
        {"kWh": values},
        index=idx,
    )
    df.to_csv(path)


# ============================ TESTS ============================


@pytest.mark.integration
def test_cli_run_success(tmp_path: Path):
    weather_csv = tmp_path / "weather.csv"
    energy_csv = tmp_path / "energy.csv"
    output_json = tmp_path / "result.json"

    write_weather_csv(weather_csv)
    write_energy_csv(energy_csv)

    cmd = [
        sys.executable,
        "-m",
        "diswet.cli",
        "run",
        "--weather",
        str(weather_csv),
        "--energy",
        str(energy_csv),
        "--intervention-date",
        "2020-01-01",
        "--out",
        str(output_json),
    ]

    subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=True,
    )

    assert output_json.exists()

    with output_json.open("r", encoding="utf-8") as f:
        payload = json.load(f)

    assert "hourly_energy" in payload
    assert "impact" in payload
    assert "reduction_ratio" in payload["impact"]


@pytest.mark.integration
def test_cli_run_schema_validation_fails(tmp_path: Path):
    # weather missing required column T2M
    weather_csv = tmp_path / "weather_bad.csv"
    energy_csv = tmp_path / "energy.csv"
    output_json = tmp_path / "result.json"

    idx = pd.date_range("2020-01-01", periods=24, freq="h")
    pd.DataFrame({"BAD": np.zeros(24)}, index=idx).to_csv(weather_csv)
    write_energy_csv(energy_csv)

    cmd = [
        sys.executable,
        "-m",
        "diswet.cli",
        "run",
        "--weather",
        str(weather_csv),
        "--energy",
        str(energy_csv),
        "--intervention-date",
        "2020-01-01",
        "--out",
        str(output_json),
    ]

    completed = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
    )

    assert completed.returncode != 0
    assert "missing required columns" in completed.stderr.lower() or completed.stderr
