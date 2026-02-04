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

    def run(self, weather: pd.DataFrame, energy: pd.DataFrame, parameter: str = "T2M", delta: float = 1.0, baseline_result: DisWeTResult = None) -> SensitivityResult:
        self.logger.info(f"Running Sensitivity Analysis: {parameter} + {delta}")
        
        # Baseline
        if baseline_result:
            baseline_res = baseline_result
        else:
            baseline_res = self.engine.run(weather, energy)
        
        baseline_impact = baseline_res.impact.reduction_ratio
        
        # Extract calibration factors to ensure perturbed run uses same model parameters
        calibration_factors = baseline_res.hourly_energy.calibration_factors
        reference_temp_mean = baseline_res.hourly_energy.temperature_mean

        # Perturbed
        weather_perturbed = weather.copy()
        if parameter in weather_perturbed.columns:
            weather_perturbed[parameter] += delta
        else:
            raise ValueError(f"Parameter {parameter} not found in weather data")

        # Run with fixed calibration factors and suppressed warnings
        perturbed_res = self.engine.run(
            weather_perturbed, 
            energy, 
            calibration_factors=calibration_factors,
            reference_temp_mean=reference_temp_mean,
            suppress_warnings=True,
            write_results=False
        )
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

    def run_tornado_analysis(self, weather: pd.DataFrame, energy: pd.DataFrame, param_deltas: dict[str, float], baseline_result: DisWeTResult = None) -> list[tuple[str, float, float]]:
        """
        Run sensitivity analysis for multiple parameters to generate data for a Tornado Chart.
        
        Args:
            weather: Weather DataFrame
            energy: Energy DataFrame
            param_deltas: Dictionary mapping parameter names to their delta values
            baseline_result: Optional pre-computed baseline result
            
        Returns:
            List of tuples (parameter_name, delta_value, change_percent)
        """
        self.logger.info("Running Tornado Analysis")
        
        if baseline_result:
            baseline_res = baseline_result
        else:
            baseline_res = self.engine.run(weather, energy)
            
        baseline = baseline_res.impact.reduction_ratio
        calibration_factors = baseline_res.hourly_energy.calibration_factors
        reference_temp_mean = baseline_res.hourly_energy.temperature_mean
        
        results = []
        for p, d in param_deltas.items():
            w = weather.copy()
            if p not in w.columns:
                self.logger.warning(f"Parameter {p} not found in weather data, skipping.")
                continue
                
            w[p] = w[p] + d
            
            # Run with fixed calibration factors and suppressed warnings
            r = self.engine.run(
                w, 
                energy, 
                calibration_factors=calibration_factors,
                reference_temp_mean=reference_temp_mean,
                suppress_warnings=True,
                write_results=False
            )
            
            change = 0.0 if baseline == 0 else ((r.impact.reduction_ratio - baseline) / baseline) * 100.0
            results.append((p, d, change))
            
        return results

