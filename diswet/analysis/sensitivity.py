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

class UncertaintyVisualization:
    def __init__(self, engine: DisWeTEngine):
        self.engine = engine
        self.logger = logging.getLogger("DisWeT-UncertaintyViz")

    def plot_tornado_chart(self, weather: pd.DataFrame, energy: pd.DataFrame, param_deltas: dict[str, float], output_path):
        import matplotlib.pyplot as plt
        import numpy as np
        baseline_res = self.engine.run(weather, energy)
        baseline = baseline_res.impact.reduction_ratio
        results = []
        for p, d in param_deltas.items():
            w = weather.copy()
            if p not in w.columns:
                continue
            w[p] = w[p] + d
            r = self.engine.run(w, energy)
            change = 0.0 if baseline == 0 else ((r.impact.reduction_ratio - baseline) / baseline) * 100.0
            results.append((p, d, change))
        if not results:
            return
        results.sort(key=lambda x: abs(x[2]), reverse=True)
        labels = [f"{p} (+{d})" for p, d, _ in results]
        changes = np.array([c for _, _, c in results], dtype=float)
        colors = ["#d62728" if c < 0 else "#2ca02c" for c in changes]
        y = np.arange(len(labels))
        plt.figure(figsize=(10, max(6, 0.5 * len(labels))))
        plt.barh(y, changes, color=colors)
        plt.yticks(y, labels)
        plt.xlabel("% perubahan terhadap reduction ratio")
        plt.title("Uncertainty Decomposition: Tornado Chart")
        for i, v in enumerate(changes):
            plt.text(v + (1 if v >= 0 else -1), i, f"{v:.2f}%", va="center")
        plt.axvline(0, color="black", linewidth=0.8)
        plt.tight_layout()
        try:
            from pathlib import Path
            path = Path(output_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(path, format="pdf", bbox_inches="tight")
        finally:
            plt.close()
