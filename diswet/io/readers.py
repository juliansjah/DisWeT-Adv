"""
Data readers with robust schema validation and format handling.
Supports both standard CSV formats and DisWeT-specific Excel formats.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
import pandas as pd
import traceback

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



def _safe_to_int(x):
    """Safely convert any value to int, defaulting to 0 on failure."""
    try:
        return int(float(x))
    except (ValueError, TypeError):
        return 0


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
        # Robust CSV Loading Strategy:
        # 1. Read as flat CSV first
        # 2. Check if DisWeT date columns are present
        # 3. If NOT present, try re-reading as standard time-series (index_col=0)
        
        df = pd.read_csv(path)
        
        # Check for DisWeT date columns (YEAR, MO, DY, HR)
        if not {'YEAR', 'MO', 'DY', 'HR'}.issubset(df.columns):
            # Not DisWeT format. Try standard time-series load.
            try:
                df_std = pd.read_csv(path, index_col=0, parse_dates=True)
                if isinstance(df_std.index, pd.DatetimeIndex):
                    df = df_std
            except Exception:
                # Fallback to flat df if standard load fails
                pass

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
            # Explicitly convert to integer to avoid potential type issues
            date_df = df[required_date_cols].rename(
                columns={'YEAR': 'year', 'MO': 'month', 'DY': 'day', 'HR': 'hour'}
            )
            for col in date_df.columns:
                # Use robust safe conversion
                date_df[col] = date_df[col].apply(_safe_to_int)
            
            df['datetime'] = pd.to_datetime(date_df)
            df.set_index('datetime', inplace=True)
        except Exception as e:
            raise ValueError(f"Failed to parse DisWeT date columns: {e}") from e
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
        except Exception:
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
        # Robust CSV Loading Strategy:
        # 1. Read as flat CSV first
        # 2. Check if DisWeT date columns are present
        # 3. If NOT present, try re-reading as standard time-series (index_col=0)
        
        df = pd.read_csv(path)
        
        # Check for DisWeT date columns (Tahun/YEAR, MO)
        has_diswet_cols = (
            {'Tahun', 'MO'}.issubset(df.columns) or 
            {'YEAR', 'MO'}.issubset(df.columns)
        )
        
        if not has_diswet_cols:
            # Not DisWeT format. Try standard time-series load.
            try:
                df_std = pd.read_csv(path, index_col=0, parse_dates=True)
                if isinstance(df_std.index, pd.DatetimeIndex):
                    df = df_std
            except Exception:
                pass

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
            date_df = df[['Tahun', 'MO', 'day']].rename(
                columns={'Tahun': 'year', 'MO': 'month'}
            )
            for col in date_df.columns:
                date_df[col] = date_df[col].apply(_safe_to_int)
                
            df['datetime'] = pd.to_datetime(date_df)
            df.set_index('datetime', inplace=True)
        except Exception as e:
            traceback.print_exc()
            raise ValueError(f"Failed to parse DisWeT energy date columns: {e}") from e
    # English Format: YEAR, MO
    elif 'YEAR' in df.columns and 'MO' in df.columns:
        try:
            df['day'] = 1
            date_df = df[['YEAR', 'MO', 'day']].rename(
                columns={'YEAR': 'year', 'MO': 'month'}
            )
            for col in date_df.columns:
                date_df[col] = date_df[col].apply(_safe_to_int)

            df['datetime'] = pd.to_datetime(date_df)
            df.set_index('datetime', inplace=True)
        except Exception as e:
            raise ValueError(f"Failed to parse date columns: {e}") from e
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
