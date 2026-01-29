from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict
import json
import pandas as pd


@dataclass(frozen=True)
class ImpactSummary:
    pre_mean: float
    post_mean: float
    reduction_ratio: float


@dataclass(frozen=True)
class HourlyEnergyResult:
    mean: pd.Series
    std: pd.Series


@dataclass(frozen=True)
class DisWeTResult:
    hourly_energy: HourlyEnergyResult
    impact: ImpactSummary

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hourly_energy": {
                "index": self.hourly_energy.mean.index.astype(str).tolist(),
                "kWh_mean": self.hourly_energy.mean.tolist(),
                "kWh_std": self.hourly_energy.std.tolist(),
            },
            "impact": {
                "pre_mean": self.impact.pre_mean,
                "post_mean": self.impact.post_mean,
                "reduction_ratio": self.impact.reduction_ratio,
            },
        }

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)
