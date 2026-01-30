"""
Domain models for DisWeT Core.

Defines immutable, typed data structures used across
engine, analysis, and reporting layers.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

import pandas as pd

__all__ = [
    "HourlyEnergyResult",
    "InterventionImpact",
    "DisWeTResult",
]


# ============================ RESULTS ============================


@dataclass(frozen=True)
class HourlyEnergyResult:
    """
    Result of hourly downscaled energy estimation.
    """

    data: pd.DataFrame
    calibration_factors: pd.Series | None = None  # Added for sensitivity analysis consistency
    temperature_mean: float | None = None         # Added for sensitivity analysis (reference temp)

    def validate(self) -> None:
        required = {"kWh_mean", "kWh_std"}
        missing = required - set(self.data.columns)
        if missing:
            raise ValueError(f"HourlyEnergyResult missing columns: {missing}")
        if not isinstance(self.data.index, pd.DatetimeIndex):
            raise TypeError("HourlyEnergyResult index must be DatetimeIndex")

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.data.index.astype(str).tolist(),
            "kWh_mean": self.data["kWh_mean"].tolist(),
            "kWh_std": self.data["kWh_std"].tolist(),
        }


# ============================ IMPACT ============================


@dataclass(frozen=True)
class InterventionImpact:
    """
    Impact estimation of an intervention event.
    """

    reduction_ratio: float
    pre_mean: float
    post_mean: float
    
    # New metrics for broader impact
    co2_avoided_kg: float = 0.0  # Estimated CO2 reduction
    cost_savings: float = 0.0    # Estimated financial savings
    
    # Statistical Significance
    p_value: float = 1.0
    test_type: str = "N/A"
    is_significant: bool = False
    confidence_interval: tuple[float, float] | None = None

    def validate(self) -> None:
        # Relaxed validation: reduction_ratio can be negative (increase in consumption)
        # if not 0 <= self.reduction_ratio <= 1:
        #    raise ValueError("reduction_ratio must be within [0, 1]")
        if self.pre_mean <= 0:
            raise ValueError("pre_mean must be positive")
        if self.post_mean < 0:
            raise ValueError("post_mean cannot be negative")

    def to_dict(self) -> dict[str, float | str | bool | tuple[float, float] | None]:
        return {
            "reduction_ratio": self.reduction_ratio,
            "pre_mean": self.pre_mean,
            "post_mean": self.post_mean,
            "co2_avoided_kg": self.co2_avoided_kg,
            "cost_savings": self.cost_savings,
            "p_value": self.p_value,
            "test_type": self.test_type,
            "is_significant": self.is_significant,
            "confidence_interval": self.confidence_interval
        }


# ============================ PIPELINE ============================


@dataclass(frozen=True)
class DisWeTResult:
    """
    Aggregated result of a full DisWeT run.
    """

    hourly_energy: HourlyEnergyResult
    impact: InterventionImpact
    uncertainty_params: list[dict] = field(default_factory=list)

    def validate(self) -> None:
        self.hourly_energy.validate()
        self.impact.validate()

    def to_dict(self) -> dict[str, Any]:
        """
        Convert result to pure-Python dictionary (JSON-serializable).
        """
        self.validate()
        return {
            "hourly_energy": self.hourly_energy.to_dict(),
            "impact": self.impact.to_dict(),
            "uncertainty_params": self.uncertainty_params,
        }

    def to_json(self, *, indent: int = 2) -> str:
        """
        Serialize result to JSON string.
        """
        return json.dumps(self.to_dict(), indent=indent)
