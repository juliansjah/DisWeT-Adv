"""
Data readers with robust schema validation and format handling.
Supports both standard CSV formats and DisWeT-specific Excel formats.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
import pandas as pd
import numpy as np

__all__ = [
    "read_weather_csv",
    "read_energy_csv",
    "load_weather_data",
    "load_energy_data",
]


# ============================ HELPERS ============================


def _validate_columns(df: pd.DataFrame, required: Iterable[str], name: str) -> None:
    missing = set(required) - set(df.columns)
    if missing:
        raise ValueError(f"{name} data missing required columns: {missing}")


def _validate_datetime_index(df: pd.DataFrame, name: str) -> None:
    if not isinstance(df.index, pd.DatetimeIndex):
        raise TypeError(f"{name} data index must be DatetimeIndex")

    if df.index.has_duplicates:
        raise ValueError(f"{name} data index contains duplicates")


def _validate_frequency(
    df: pd.DataFrame,
    expected: str,
    name: str,
) -> None:
    if len(df) < 3:
        return  # Too few points to infer frequency
        
    inferred = pd.infer_freq(df.index)

    if inferred is None:
        # Try to guess from diff
        diffs = df.index.to_series().diff().dropna()
        if len(diffs) > 0:
            min_diff = diffs.min()
            if expected.upper().startswith('H') and min_diff == pd.Timedelta(hours=1):
                return
            if expected.upper().startswith('M') and min_diff >= pd.Timedelta(days=28):
                return
        
        # Warning only, don't crash for robust loading
        print(f"WARNING: {name} frequency could not be strictly inferred.")
        return

    # Normalize frequency string for comparison (e.g. 'h' vs 'H')
    inferred_norm = inferred.upper()
    expected_norm = expected.upper()

    if not inferred_norm.startswith(expected_norm):
        # Allow some flexibility (e.g. 'MS' vs 'M')
        if expected_norm == 'M' and 'M' in inferred_norm:
            return
        raise ValueError(f"{name} frequency mismatch: expected {expected}, got {inferred}")


def _validate_timezone(df: pd.DataFrame, name: str) -> None:
    if df.index.tz is None:
        raise ValueError(f"{name} CSV DatetimeIndex must be timezone-aware (e.g. UTC)")


# ============================ ROBUST LOADERS ============================

def load_weather_data(path: Path | str) -> pd.DataFrame:
    """
    Robustly load weather data from Excel or CSV.
    Handles:
    - Column renaming (suhu_jam -> T2M)
    - DisWeT date format (YEAR, MO, DY, HR)
    - Datetime indexing
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Weather file not found: {path}")

    # 1. Load Data
    if path.suffix.lower() in ['.xls', '.xlsx']:
        df = pd.read_excel(path)
    else:
        # Try reading as standard time-series CSV first (index_col=0)
        try:
            df_std = pd.read_csv(path, index_col=0, parse_dates=True)
            if isinstance(df_std.index, pd.DatetimeIndex):
                df = df_std
            else:
                df = pd.read_csv(path)
        except Exception:
            df = pd.read_csv(path)

    # 2. Standardize Columns
    # Map common Indonesian/Alternative names to DisWeT standard
    column_map = {
        'suhu_jam': 'T2M',
        'Temperature': 'T2M',
        'Temp': 'T2M',
        'T2M_C': 'T2M'
    }
    df.rename(columns=column_map, inplace=True)

    # 3. Construct Datetime Index
    # Check for DisWeT specific columns first
    required_date_cols = ['YEAR', 'MO', 'DY', 'HR']
    if all(col in df.columns for col in required_date_cols):
        try:
            df['datetime'] = pd.to_datetime(
                df[['YEAR', 'MO', 'DY', 'HR']].rename(
                    columns={'YEAR': 'year', 'MO': 'month', 'DY': 'day', 'HR': 'hour'}
                )
            )
            df.set_index('datetime', inplace=True)
        except Exception as e:
            raise ValueError(f"Failed to parse DisWeT date columns: {e}")
    # Check for existing datetime column
    elif 'timestamp' in df.columns:
        df['datetime'] = pd.to_datetime(df['timestamp'])
        df.set_index('datetime', inplace=True)
    elif 'date' in df.columns:
        df['datetime'] = pd.to_datetime(df['date'])
        df.set_index('datetime', inplace=True)
    else:
        # Try to use index if it looks like a date
        try:
            df.index = pd.to_datetime(df.index)
        except:
            pass

    # 4. Validation
    _validate_columns(df, ["T2M"], "Weather")
    _validate_datetime_index(df, "Weather")
    
    # Optional: Sort index
    df.sort_index(inplace=True)
    
    return df


def load_energy_data(path: Path | str) -> pd.DataFrame:
    """
    Robustly load energy data from Excel or CSV.
    Handles:
    - Column renaming (kWh PLN -> kWh)
    - DisWeT date format (Tahun, MO -> Datetime)
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Energy file not found: {path}")

    # 1. Load Data
    if path.suffix.lower() in ['.xls', '.xlsx']:
        df = pd.read_excel(path)
    else:
        # Try reading as standard time-series CSV first (index_col=0)
        try:
            df_std = pd.read_csv(path, index_col=0, parse_dates=True)
            if isinstance(df_std.index, pd.DatetimeIndex):
                df = df_std
            else:
                df = pd.read_csv(path)
        except Exception:
            df = pd.read_csv(path)

    # 2. Check validity (avoid loading weather file as energy)
    if 'T2M' in df.columns or ('YEAR' in df.columns and 'HR' in df.columns):
        print(f"WARNING: File {path.name} looks like weather data, but is being loaded as energy.")

    # 3. Standardize Columns
    column_map = {
        'kWh PLN': 'kWh',
        'kwh': 'kWh',
        'KWH': 'kWh',
        'Konsumsi': 'kWh'
    }
    df.rename(columns=column_map, inplace=True)

    # 4. Construct Datetime Index
    # DisWeT Format: Tahun, MO
    if 'Tahun' in df.columns and 'MO' in df.columns:
        try:
            df['day'] = 1
            df['datetime'] = pd.to_datetime(
                df[['Tahun', 'MO', 'day']].rename(
                    columns={'Tahun': 'year', 'MO': 'month'}
                )
            )
            df.set_index('datetime', inplace=True)
        except Exception as e:
            raise ValueError(f"Failed to parse DisWeT energy date columns: {e}")
    # English Format: YEAR, MO
    elif 'YEAR' in df.columns and 'MO' in df.columns:
        try:
            df['day'] = 1
            df['datetime'] = pd.to_datetime(
                df[['YEAR', 'MO', 'day']].rename(
                    columns={'YEAR': 'year', 'MO': 'month'}
                )
            )
            df.set_index('datetime', inplace=True)
        except Exception as e:
            raise ValueError(f"Failed to parse date columns: {e}")
    elif 'timestamp' in df.columns:
        df['datetime'] = pd.to_datetime(df['timestamp'])
        df.set_index('datetime', inplace=True)

    # 5. Validation
    _validate_columns(df, ["kWh"], "Energy")
    _validate_datetime_index(df, "Energy")
    
    # Optional: Sort index
    df.sort_index(inplace=True)
    
    return df


# ============================ STRICT READERS (LEGACY/CLI) ============================


def read_weather_csv(path: Path) -> pd.DataFrame:
    """
    Read and validate hourly weather CSV (Strict Mode).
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
    Read and validate monthly energy CSV (Strict Mode).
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
