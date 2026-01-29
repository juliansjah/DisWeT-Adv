from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import logging

import numpy as np
import pandas as pd

from .models import (
    HourlyEnergyResult,
    InterventionImpact,
    DisWeTResult,
)
from .visualization import save_results

# ============================ CONFIG ============================


@dataclass(frozen=True)
class DisWeTConfig:
    intervention_date: pd.Timestamp
    results_dir: Path
    monte_carlo_iter: int = 1000
    random_seed: int = 42


# ============================ ERRORS ============================


class DisWeTError(RuntimeError):
    """Base exception for DisWeT."""


class DataValidationError(DisWeTError):
    pass


# ============================ CORE ENGINE ============================


class DisWeTEngine:
    """
    Core deterministic DisWeT engine.

    - Stateless
    - Typed
    - Free from I/O and CLI concerns
    """

    def __init__(self, config: DisWeTConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        np.random.seed(config.random_seed)

    # --------------------- VALIDATION ---------------------

    @staticmethod
    def validate_dataframe(df: pd.DataFrame, required: tuple[str, ...]) -> None:
        missing = set(required) - set(df.columns)
        if missing:
            raise DataValidationError(f"Missing columns: {missing}")

        if df.empty:
            raise DataValidationError("DataFrame is empty")

        if not isinstance(df.index, pd.DatetimeIndex):
            raise DataValidationError("Index must be DatetimeIndex")

    # --------------------- DOWNSCALING ---------------------

    def downscale_energy(
        self,
        monthly_energy: pd.DataFrame,
        hourly_weather: pd.DataFrame,
    ) -> HourlyEnergyResult:

        self.validate_dataframe(monthly_energy, ("kWh",))
        self.validate_dataframe(hourly_weather, ("T2M",))

        weather = hourly_weather.copy()
        
        # --- SCIENTIFIC DATA QUALITY CHECK ---
        # Log missing data statistics before interpolation for traceability
        missing_mask = (weather["T2M"] <= -100) | (weather["T2M"].isna())
        missing_count = missing_mask.sum()
        
        if missing_count > 0:
            missing_pct = (missing_count / len(weather)) * 100
            
            # Check for large gaps (e.g. > 24 hours consecutive missing)
            # Create a group id that changes every time the mask value changes
            # This allows us to count consecutive True values in missing_mask
            gap_groups = (missing_mask != missing_mask.shift()).cumsum()
            max_gap = missing_mask.groupby(gap_groups).sum().max()
            
            if max_gap > 24:
                self.logger.error(
                    f"CRITICAL DATA QUALITY: Found gap of {max_gap} consecutive hours. "
                    "Interpolation over >24h introduces significant uncertainty."
                )
            
            self.logger.warning(
                f"Data Quality Alert: Found {missing_count} ({missing_pct:.2f}%) missing/invalid weather points. "
                f"Max consecutive gap: {max_gap} hours. "
                "These will be interpolated. High missing % reduces scientific confidence."
            )

        # Handle missing values (e.g. -999) and interpolate
        weather["T2M"] = weather["T2M"].where(weather["T2M"] > -100, np.nan)
        weather["T2M"] = weather["T2M"].interpolate(method="time").ffill().bfill()

        weather["month"] = weather.index.to_period("M")
        weather["_dt_index"] = weather.index

        energy = monthly_energy.copy()
        energy["month"] = energy.index.to_period("M")

        merged = weather.merge(energy, on="month", how="inner")

        if merged.empty:
            raise DataValidationError("No overlapping period after alignment")

        base = merged["kWh"] / merged.groupby("month")["kWh"].transform("count")
        
        # Calculate temp effect with clean data
        temp_effect = 0.02 * (merged["T2M"] - merged["T2M"].mean())

        samples = []
        for _ in range(self.config.monte_carlo_iter):
            noise = np.random.normal(0, 0.05, len(base))
            # Apply effect and clip to non-negative
            hourly_sample = base * (1 + temp_effect + noise)
            hourly_sample = hourly_sample.clip(lower=0)
            samples.append(hourly_sample)

        samples = np.vstack(samples)
        
        # Calculate initial mean and std
        raw_mean = samples.mean(axis=0)
        raw_std = samples.std(axis=0)

        # Mass Balance Calibration: Normalize to match monthly totals
        # This ensures sum(hourly) == monthly_total
        temp_df = pd.DataFrame({
            "month": merged["month"],
            "raw_mean": raw_mean,
            "target_total": merged["kWh"]
        })
        
        # Calculate sum of simulated hourly energy per month
        monthly_sim_sum = temp_df.groupby("month")["raw_mean"].transform("sum")
        
        # Calculate scaling factor (target / simulated_sum)
        # Avoid division by zero
        scaling_factor = temp_df["target_total"] / monthly_sim_sum.replace(0, 1)
        
        # Apply scaling
        final_mean = raw_mean * scaling_factor
        final_std = raw_std * scaling_factor

        result = merged[[]].copy()
        result["kWh_mean"] = final_mean
        result["kWh_std"] = final_std
        result.index = pd.DatetimeIndex(merged["_dt_index"])

        hourly = HourlyEnergyResult(result)
        hourly.validate()

        return hourly

    # --------------------- IMPACT ---------------------

    def estimate_intervention_impact(
        self, hourly: HourlyEnergyResult
    ) -> InterventionImpact:

        df = hourly.data

        pre = df.loc[df.index < self.config.intervention_date, "kWh_mean"]
        post = df.loc[df.index >= self.config.intervention_date, "kWh_mean"]

        if len(pre) < 100 or len(post) < 100:
            raise DisWeTError("Insufficient data for impact estimation")

        reduction = 1 - post.mean() / pre.mean()
        
        # Broader Impact Calculations
        # Assumptions:
        # - Grid Emission Factor: 0.87 kgCO2/kWh (Java-Bali Grid approx)
        # - Electricity Tariff: 1444.70 IDR/kWh (PLN R1 Non-Subsidy approx)
        # These should ideally be configurable, but hardcoded for now as baseline.
        
        GRID_EMISSION_FACTOR = 0.87
        TARIFF_IDR = 1444.70
        
        # Calculate total energy saved over the post-intervention period
        # Baseline energy (if intervention didn't happen) = pre_mean * hours
        post_hours = len(post)
        baseline_energy_total = pre.mean() * post_hours
        actual_energy_total = post.sum()
        
        energy_saved_total = baseline_energy_total - actual_energy_total
        
        # Ensure savings are not negative for these metrics (or allow them if consumption increased)
        co2_avoided = energy_saved_total * GRID_EMISSION_FACTOR
        cost_savings = energy_saved_total * TARIFF_IDR

        impact = InterventionImpact(
            reduction_ratio=float(reduction),
            pre_mean=float(pre.mean()),
            post_mean=float(post.mean()),
            co2_avoided_kg=float(co2_avoided),
            cost_savings=float(cost_savings)
        )
        impact.validate()

        return impact

    # --------------------- RUN ---------------------

    def run(
        self,
        weather: pd.DataFrame,
        energy: pd.DataFrame,
    ) -> DisWeTResult:
        """
        Execute full DisWeT pipeline.
        """

        self.logger.info("Running DisWeT Engine")

        hourly = self.downscale_energy(energy, weather)
        impact = self.estimate_intervention_impact(hourly)

        result = DisWeTResult(
            hourly_energy=hourly,
            impact=impact,
        )
        result.validate()

        if self.config.results_dir:
            self.logger.info(f"Saving results to {self.config.results_dir}")
            try:
                # Pass weather dataframe for correlation plotting
                save_results(result, self.config.results_dir, weather_df=weather)
            except Exception as e:
                self.logger.error(f"Failed to save results: {e}")

        return result
