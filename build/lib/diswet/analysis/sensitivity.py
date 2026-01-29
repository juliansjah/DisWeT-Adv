from __future__ import annotations
from dataclasses import dataclass
import pandas as pd
import logging
from ..core.diswet_engine import DisWeTEngine, DisWeTResult

@dataclass
class SensitivityResult:
    parameter: str
    delta: float
    baseline_reduction: float
    perturbed_reduction: float
    change_pct: float

class SensitivityAnalyzer:
    def __init__(self, engine: DisWeTEngine):
        self.engine = engine
        self.logger = logging.getLogger("DisWeT-Sensitivity")

    def run(self, weather: pd.DataFrame, energy: pd.DataFrame, parameter: str = "T2M", delta: float = 1.0) -> SensitivityResult:
        self.logger.info(f"Running Sensitivity Analysis: {parameter} + {delta}")
        
        # Baseline
        baseline_res = self.engine.run(weather, energy)
        baseline_impact = baseline_res.impact.reduction_ratio

        # Perturbed
        weather_perturbed = weather.copy()
        if parameter in weather_perturbed.columns:
            weather_perturbed[parameter] += delta
        else:
            raise ValueError(f"Parameter {parameter} not found in weather data")

        perturbed_res = self.engine.run(weather_perturbed, energy)
        perturbed_impact = perturbed_res.impact.reduction_ratio

        # Avoid division by zero
        if baseline_impact == 0:
            change = 0.0
        else:
            change = ((perturbed_impact - baseline_impact) / baseline_impact) * 100

        result = SensitivityResult(
            parameter=parameter,
            delta=delta,
            baseline_reduction=baseline_impact,
            perturbed_reduction=perturbed_impact,
            change_pct=change
        )
        
        self.logger.info(f"Sensitivity Result: Baseline={baseline_impact:.4f}, Perturbed={perturbed_impact:.4f}, Change={change:.2f}%")
        return result
