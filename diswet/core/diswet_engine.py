from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import logging

import numpy as np
import pandas as pd
from scipy import stats  # Added for statistical testing

from .models import (
    HourlyEnergyResult,
    InterventionImpact,
    DisWeTResult,
)
from .uncertainty import CascadedUncertaintyFramework
from .visualization import save_results

# ============================ CONFIG ============================


@dataclass(frozen=True)
class DisWeTConfig:
    intervention_date: pd.Timestamp
    results_dir: Path
    monte_carlo_iter: int = 1000
    random_seed: int = 42
    grid_emission_factor: float = 0.87  # kgCO2/kWh (Java-Bali Grid approx)
    electricity_tariff: float = 1444.70  # IDR/kWh (PLN R1 Non-Subsidy approx)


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
        self.uncertainty_framework = CascadedUncertaintyFramework()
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
        calibration_factors: pd.Series | None = None,
        reference_temp_mean: float | None = None,
        suppress_warnings: bool = False,
    ) -> HourlyEnergyResult:

        self.validate_dataframe(monthly_energy, ("kWh",))
        self.validate_dataframe(hourly_weather, ("T2M",))

        weather = hourly_weather.copy()
        
        # --- SCIENTIFIC DATA QUALITY CHECK ---
        # 1. Physical Range Filter (Scientific Validity)
        # Treat values outside reasonable physical limits (e.g. -50C to +60C) as NaN/Invalid.
        # This handles sensor errors (e.g. -999, -9999) and extreme outliers.
        PHYSICAL_MIN, PHYSICAL_MAX = -50.0, 60.0
        
        # Log missing data statistics before interpolation for traceability
        # Check both existing NaNs and values outside physical range
        missing_mask = (weather["T2M"] < PHYSICAL_MIN) | (weather["T2M"] > PHYSICAL_MAX) | (weather["T2M"].isna())
        missing_count = missing_mask.sum()
        
        if missing_count > 0 and not suppress_warnings:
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
                f"Values outside [{PHYSICAL_MIN}, {PHYSICAL_MAX}]C treated as invalid. "
                f"Max consecutive gap: {max_gap} hours. "
                "These will be interpolated. High missing % reduces scientific confidence."
            )

        # 2. Statistical Outlier Detection (Z-score)
        # Identify values that are statistically improbable (e.g. > 3 std dev from mean)
        # We calculate this on valid data only (after physical filter)
        valid_data = weather.loc[(weather["T2M"] >= PHYSICAL_MIN) & (weather["T2M"] <= PHYSICAL_MAX), "T2M"]
        if not valid_data.empty:
            # Check for zero variance to avoid RuntimeWarning from stats.zscore
            if valid_data.std() < 1e-9:
                 z_scores = np.zeros(len(valid_data))
            else:
                z_scores = np.abs(stats.zscore(valid_data))
                
            outliers = z_scores > 3
            outlier_count = np.sum(outliers)
            
            if outlier_count > 0 and not suppress_warnings:
                self.logger.warning(
                    f"Statistical Outlier Alert: Found {outlier_count} data points with Z-score > 3. "
                    "These are physically possible but statistically extreme. Kept for analysis."
                )

        # Handle missing values: Set outliers to NaN, then interpolate
        weather["T2M"] = weather["T2M"].where(
            (weather["T2M"] >= PHYSICAL_MIN) & (weather["T2M"] <= PHYSICAL_MAX), 
            np.nan
        )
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
        if reference_temp_mean is not None:
            t_mean = reference_temp_mean
        else:
            t_mean = merged["T2M"].mean()

        temp_effect = 0.02 * (merged["T2M"] - t_mean)

        # Optimized Monte Carlo with running statistics to avoid OOM with high iterations
        n_iter = self.config.monte_carlo_iter
        sum_x = np.zeros(len(base))
        sum_x2 = np.zeros(len(base))

        for _ in range(n_iter):
            noise = np.random.normal(0, 0.05, len(base))
            # Apply effect and clip to non-negative
            hourly_sample = base * (1 + temp_effect + noise)
            hourly_sample = hourly_sample.clip(lower=0)
            
            sum_x += hourly_sample
            sum_x2 += hourly_sample**2

        # Calculate initial mean and std
        raw_mean = sum_x / n_iter
        # Variance = E[X^2] - (E[X])^2
        raw_var = (sum_x2 / n_iter) - (raw_mean**2)
        # Numerical stability: clip variance to >= 0
        raw_var = np.maximum(raw_var, 0)
        raw_std = np.sqrt(raw_var)

        # Mass Balance Calibration: Normalize to match monthly totals
        # This ensures sum(hourly) == monthly_total
        temp_df = pd.DataFrame({
            "month": merged["month"],
            "raw_mean": raw_mean,
            "target_total": merged["kWh"]
        })
        
        # Calculate sum of simulated hourly energy per month
        monthly_sim_sum = temp_df.groupby("month")["raw_mean"].transform("sum")
        
        if calibration_factors is not None:
            # Use provided calibration factors (Sensitivity/Prediction Mode)
            scaling_factor = calibration_factors
            # Ensure alignment is handled by caller or index
        else:
            # Calculate scaling factor (target / simulated_sum) (Calibration Mode)
            # Avoid division by zero
            scaling_factor = temp_df["target_total"] / monthly_sim_sum.replace(0, 1)
        
        # Apply scaling
        final_mean = raw_mean * scaling_factor
        final_std = raw_std * scaling_factor

        result = merged[[]].copy()
        result["kWh_mean"] = final_mean
        result["kWh_std"] = final_std
        result["T2M"] = merged["T2M"]
        if "RH2M" in merged.columns:
            result["RH2M"] = merged["RH2M"]
        result.index = pd.DatetimeIndex(merged["_dt_index"])

        hourly = HourlyEnergyResult(
            result, 
            calibration_factors=scaling_factor,
            temperature_mean=t_mean
        )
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

        # --- 1. Occupant Behavior Variance (OBV) ---
        if "T2M" in df.columns:
            pre_t2m = df.loc[df.index < self.config.intervention_date, "T2M"]
            post_t2m = df.loc[df.index >= self.config.intervention_date, "T2M"]
            
            # Simple regression for Pre
            slope_pre, intercept_pre, _, _, _ = stats.linregress(pre_t2m, pre)
            residuals_pre = pre - (slope_pre * pre_t2m + intercept_pre)
            variance_pre = np.var(residuals_pre)
            
            # Simple regression for Post
            slope_post, intercept_post, _, _, _ = stats.linregress(post_t2m, post)
            residuals_post = post - (slope_post * post_t2m + intercept_post)
            variance_post = np.var(residuals_post)
            
            obv_std = np.sqrt(max(0, variance_post - variance_pre))
            baseline_energy = pre.mean()
            
            self.uncertainty_framework.register_uncertainty(
                name='occupant_behavior_variance',
                stage=CascadedUncertaintyFramework.STAGE_MODEL,
                category=CascadedUncertaintyFramework.CATEGORY_ALEATORY,
                distribution='normal',
                mean=0.0,
                std=obv_std / baseline_energy if baseline_energy > 0 else 0.0
            )

        # --- 3. Technology Degradation Rate (TDR) ---
        degradation_rate_mean = 0.008  # 0.8%/year
        degradation_rate_std = 0.003   # 0.3%/year
        
        self.uncertainty_framework.register_uncertainty(
            name='technology_degradation',
            stage=CascadedUncertaintyFramework.STAGE_ECONOMIC,
            category=CascadedUncertaintyFramework.CATEGORY_EPISTEMIC,
            distribution='normal',
            mean=degradation_rate_mean,
            std=degradation_rate_std
        )
        
        # --- 4. Anthropogenic Heat Feedback (AHF) ---
        self.uncertainty_framework.register_uncertainty(
            name='anthropogenic_heat_feedback',
            stage=CascadedUncertaintyFramework.STAGE_MODEL,
            category=CascadedUncertaintyFramework.CATEGORY_SCENARIO,
            distribution='lognormal',
            mean=0.0,
            std=0.15  # 15% uncertainty
        )

        reduction = 1 - post.mean() / pre.mean()
        
        # Broader Impact Calculations
        # Using configurable values from config
        
        GRID_EMISSION_FACTOR = self.config.grid_emission_factor
        TARIFF_IDR = self.config.electricity_tariff
        
        # Calculate total energy saved over the post-intervention period
        # Baseline energy (if intervention didn't happen) = pre_mean * hours
        post_hours = len(post)
        baseline_energy_total = pre.mean() * post_hours
        actual_energy_total = post.sum()
        
        energy_saved_total = baseline_energy_total - actual_energy_total
        
        # Ensure savings are not negative for these metrics (or allow them if consumption increased)
        co2_avoided = energy_saved_total * GRID_EMISSION_FACTOR
        cost_savings = energy_saved_total * TARIFF_IDR

        # --- STATISTICAL SIGNIFICANCE TESTING ---
        
        # Zero Variance Check (Edge Case)
        pre_std = pre.std()
        post_std = post.std()
        
        if np.isclose(pre_std, 0) and np.isclose(post_std, 0):
            test_type = "Deterministic (Zero Variance)"
            mean_diff = pre.mean() - post.mean()
            
            if np.isclose(mean_diff, 0):
                p_value = 1.0
            else:
                p_value = 0.0
                
            confidence_interval = (float(mean_diff), float(mean_diff))
            is_significant = p_value < 0.05
            
        else:
            # 1. Normality Test (Shapiro-Wilk)
            # Note: Shapiro-Wilk is sensitive to large samples (N>5000), but we use it as a heuristic.
            # If p > 0.05, assume normal.
            try:
                # Subsample if too large for Shapiro to avoid warning/error
                sample_size = min(len(pre), 5000)
                _, p_norm_pre = stats.shapiro(pre.sample(n=sample_size, random_state=42))
                _, p_norm_post = stats.shapiro(post.sample(n=sample_size, random_state=42))
                is_normal = (p_norm_pre > 0.05) and (p_norm_post > 0.05)
            except Exception:
                is_normal = False  # Fallback to non-parametric

            # 2. Hypothesis Testing
            # H0: No significant difference between Pre and Post means.
            # H1: Significant difference exists.
            if is_normal:
                test_type = "Independent t-test"
                stat, p_value = stats.ttest_ind(pre, post, equal_var=False)  # Welch's t-test
            else:
                test_type = "Mann-Whitney U"
                stat, p_value = stats.mannwhitneyu(pre, post, alternative='two-sided')

            is_significant = p_value < 0.05

            # 3. Confidence Interval (95%) for the Difference in Means
            # Using t-distribution approximation
            mean_diff = pre.mean() - post.mean()
            std_diff = np.sqrt((pre.std()**2 / len(pre)) + (post.std()**2 / len(post)))
            
            # Calculate Degrees of Freedom (Welch-Satterthwaite equation)
            n1, n2 = len(pre), len(post)
            s1, s2 = pre.std(), post.std()
            
            # Handle potentially zero variance in one group (but not both, handled above)
            if s1 == 0:
                s1 = 1e-9
            if s2 == 0:
                s2 = 1e-9
            
            dof_num = (s1**2/n1 + s2**2/n2)**2
            dof_den = (s1**2/n1)**2/(n1-1) + (s2**2/n2)**2/(n2-1)
            
            if dof_den == 0:
                dof = 1e9 # effectively infinite degrees of freedom
            else:
                dof = dof_num / dof_den
            
            # Get critical t-value for 95% CI (two-tailed)
            t_crit = stats.t.ppf(0.975, dof)
            
            ci_lower = mean_diff - t_crit * std_diff
            ci_upper = mean_diff + t_crit * std_diff
            confidence_interval = (float(ci_lower), float(ci_upper))

        impact = InterventionImpact(
            reduction_ratio=float(reduction),
            pre_mean=float(pre.mean()),
            post_mean=float(post.mean()),
            co2_avoided_kg=float(co2_avoided),
            cost_savings=float(cost_savings),
            p_value=float(p_value),
            test_type=test_type,
            is_significant=bool(is_significant),
            confidence_interval=confidence_interval
        )
        impact.validate()

        return impact

    # --------------------- RUN ---------------------

    def run(
        self,
        weather: pd.DataFrame,
        energy: pd.DataFrame,
        calibration_factors: pd.Series | None = None,
        reference_temp_mean: float | None = None,
        suppress_warnings: bool = False,
        write_results: bool = True,
    ) -> DisWeTResult:
        """
        Execute full DisWeT pipeline.
        """

        self.logger.info("Running DisWeT Engine")

        hourly = self.downscale_energy(
            energy, 
            weather, 
            calibration_factors=calibration_factors,
            reference_temp_mean=reference_temp_mean,
            suppress_warnings=suppress_warnings
        )
        impact = self.estimate_intervention_impact(hourly)

        # Collect uncertainty parameters
        uncertainty_params = [asdict(p) for p in self.uncertainty_framework.get_uncertainties()]

        result = DisWeTResult(
            hourly_energy=hourly,
            impact=impact,
            uncertainty_params=uncertainty_params,
        )
        result.validate()

        if self.config.results_dir and write_results:
            self.logger.info(f"Saving results to {self.config.results_dir}")
            try:
                save_results(
                    result, 
                    self.config.results_dir, 
                    weather_df=weather,
                    intervention_date=self.config.intervention_date
                )
            except Exception as e:
                self.logger.error(f"Failed to save results: {e}")

        return result
