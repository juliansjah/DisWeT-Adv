"""
CSV readers with schema and frequency validation.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import pandas as pd

__all__ = [
    "read_weather_csv",
    "read_energy_csv",
]


# ============================ HELPERS ============================


def _validate_columns(df: pd.DataFrame, required: Iterable[str], name: str) -> None:
    missing = set(required) - set(df.columns)
    if missing:
        raise ValueError(f"{name} CSV missing required columns: {missing}")


def _validate_datetime_index(df: pd.DataFrame, name: str) -> None:
    if not isinstance(df.index, pd.DatetimeIndex):
        raise TypeError(f"{name} CSV index must be DatetimeIndex")

    if df.index.has_duplicates:
        raise ValueError(f"{name} CSV index contains duplicates")


def _validate_frequency(
    df: pd.DataFrame,
    expected: str,
    name: str,
) -> None:
    inferred = pd.infer_freq(df.index)

    if inferred is None:
        raise ValueError(f"{name} CSV frequency cannot be inferred")

    # Normalize frequency string for comparison (e.g. 'h' vs 'H')
    inferred_norm = inferred.upper()
    expected_norm = expected.upper()

    if not inferred_norm.startswith(expected_norm):
        raise ValueError(
            f"{name} CSV frequency mismatch: expected {expected}, got {inferred}"
        )


def _validate_timezone(df: pd.DataFrame, name: str) -> None:
    if df.index.tz is None:
        raise ValueError(f"{name} CSV DatetimeIndex must be timezone-aware (e.g. UTC)")


# ============================ READERS ============================


def read_weather_csv(path: Path) -> pd.DataFrame:
    """
    Read and validate hourly weather CSV.
    Required:
    - DatetimeIndex
    - column: T2M
    - hourly frequency
    """
    if not path.exists():
        raise FileNotFoundError(path)

    df = pd.read_csv(path, index_col=0, parse_dates=True)

    _validate_columns(df, ["T2M"], "Weather")
    _validate_datetime_index(df, "Weather")
    _validate_frequency(df, "H", "Weather")

    return df


def read_energy_csv(path: Path) -> pd.DataFrame:
    """
    Read and validate monthly energy CSV.
    Required:
    - DatetimeIndex
    - column: kWh
    - monthly frequency
    """
    if not path.exists():
        raise FileNotFoundError(path)

    df = pd.read_csv(path, index_col=0, parse_dates=True)

    _validate_columns(df, ["kWh"], "Energy")
    _validate_datetime_index(df, "Energy")
    _validate_frequency(df, "M", "Energy")

    return df
