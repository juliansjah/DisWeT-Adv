"""
Visualization and export module for DisWeT results.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import numpy as np

from .models import DisWeTResult

def save_results(result: DisWeTResult, output_dir: Path, weather_df: pd.DataFrame | None = None, intervention_date: pd.Timestamp | None = None) -> None:
    """
    Save DisWeT results to disk:
    1. CSV tables (hourly energy)
    2. PNG plots (hourly energy visualization)
    3. JSON summary (impact)
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 1. Save Tables
    _save_tables(result, output_dir)
    
    # 2. Save Plots
    _save_plots(result, output_dir)
    
    # 3. Save Summary
    _save_summary(result, output_dir)
    
    # 4. Save Correlation Plot (if weather data provided)
    if weather_df is not None:
        _save_correlation_plot(result, weather_df, output_dir)
        _save_daily_profile(result, weather_df, output_dir)
    
    # 5. Save Monthly Distribution
    _save_monthly_distribution(result, output_dir)
    
    # 6. Save Annual Distribution Comparison (Pre vs Post)
    if intervention_date:
        _save_annual_comparison(result, output_dir, intervention_date)

def _save_annual_comparison(result: DisWeTResult, output_dir: Path, intervention_date: pd.Timestamp) -> None:
    """
    Plot Comparative Distribution of Annual Energy Consumption (Pre vs Post Upgrade).
    """
    try:
        df = result.hourly_energy.data
        
        # Resample to Annual Totals
        # Use 'YE' for Year End (pandas 2.2+) or 'Y' for older
        try:
            annual_totals = df["kWh_mean"].resample("YE").sum()
        except ValueError:
            annual_totals = df["kWh_mean"].resample("Y").sum()
        
        # Split into Pre and Post
        pre_mask = annual_totals.index < intervention_date
        post_mask = annual_totals.index >= intervention_date
        
        pre_data = annual_totals[pre_mask]
        post_data = annual_totals[post_mask]
        
        if pre_data.empty or post_data.empty:
            return

        # Plot
        plt.figure(figsize=(10, 6))
        
        # KDE Plot (Kernel Density Estimation)
        if pre_data.std() > 0:
            sns.kdeplot(pre_data, fill=True, label=f"Pre-Upgrade (< {intervention_date.year})", color="tab:blue", alpha=0.3)
        else:
            # Fallback for constant data
            plt.hist(pre_data, density=True, label=f"Pre-Upgrade (< {intervention_date.year})", color="tab:blue", alpha=0.3)
            
        if post_data.std() > 0:
            sns.kdeplot(post_data, fill=True, label=f"Post-Upgrade (>= {intervention_date.year})", color="tab:orange", alpha=0.3)
        else:
             # Fallback for constant data
            plt.hist(post_data, density=True, label=f"Post-Upgrade (>= {intervention_date.year})", color="tab:orange", alpha=0.3)
        
        # Rug Plot (Show individual data points)
        sns.rugplot(pre_data, color="tab:blue", height=0.1)
        sns.rugplot(post_data, color="tab:orange", height=0.1)
        
        plt.title("Annual Energy Consumption Distribution (Weather Normalized)\nPre vs Post Upgrade", fontsize=14, fontweight='bold')
        plt.xlabel("Annual Energy (kWh)", fontsize=12)
        plt.ylabel("Density", fontsize=12)
        plt.legend()
        plt.grid(True, alpha=0.3, linestyle='--')
        
        plt.savefig(output_dir / "annual_energy_distribution_comparison.png", dpi=300, bbox_inches='tight')
        plt.close()
        
    except Exception as e:
        import logging
        logging.getLogger("diswet").warning(f"Could not save annual comparison: {e}")

def _save_monthly_distribution(result: DisWeTResult, output_dir: Path) -> None:
    """
    Plot Distribution of Monthly Energy Consumption.
    1. Time Series Bar Plot of Monthly Totals.
    2. Boxplot of Monthly Totals grouped by Month (Seasonality).
    """
    try:
        df = result.hourly_energy.data
        
        # Resample to Monthly Totals
        monthly_totals = df["kWh_mean"].resample("ME").sum()
        
        # Create a DataFrame for plotting
        plot_df = pd.DataFrame({
            "Month_Date": monthly_totals.index,
            "Energy (kWh)": monthly_totals.values,
            "Month": monthly_totals.index.strftime("%b"), # Jan, Feb...
            "Month_Num": monthly_totals.index.month
        })
        
        # Plot 1: Monthly Energy Time Series (Bar Plot)
        plt.figure(figsize=(14, 7))
        sns.barplot(data=plot_df, x="Month_Date", y="Energy (kWh)", color="#1f77b4")
        
        # Format X-axis to be readable
        locs, labels = plt.xticks()
        # If too many months, show fewer labels
        if len(plot_df) > 24:
            n = len(plot_df) // 12  # Show ~1 label per year
            plt.xticks(locs[::n], [x.strftime("%Y-%m") for x in monthly_totals.index[::n]], rotation=45)
        else:
            plt.xticks(rotation=45)
            
        plt.title("Monthly Energy Consumption Time Series", fontsize=16, fontweight='bold', pad=15)
        plt.xlabel("Month", fontsize=12)
        plt.ylabel("Total Energy (kWh)", fontsize=12)
        plt.grid(True, axis='y', alpha=0.3, linestyle='--')
        plt.savefig(output_dir / "monthly_energy_timeseries.png", dpi=300, bbox_inches='tight')
        plt.close()
        
        # Plot 2: Seasonality Boxplot (Distribution by Month)
        # Only useful if we have > 12 months, but safe to plot anyway (will show single points if only 1 year)
        plt.figure(figsize=(12, 6))
        sns.boxplot(data=plot_df, x="Month", y="Energy (kWh)", hue="Month", legend=False, order=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], palette="viridis")
        sns.swarmplot(data=plot_df, x="Month", y="Energy (kWh)", order=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], color=".25", size=4)
        
        plt.title("Distribution of Monthly Energy Consumption (Seasonality)", fontsize=16, fontweight='bold', pad=15)
        plt.xlabel("Month", fontsize=12)
        plt.ylabel("Total Energy (kWh)", fontsize=12)
        plt.grid(True, axis='y', alpha=0.3, linestyle='--')
        plt.savefig(output_dir / "monthly_energy_distribution_boxplot.png", dpi=300, bbox_inches='tight')
        plt.close()
        
    except Exception as e:
        print(f"Warning: Could not create monthly distribution plots: {e}")

def _save_daily_profile(result: DisWeTResult, weather_df: pd.DataFrame, output_dir: Path) -> None:
    """
    Plot Daily Energy vs Weather (Temperature & Humidity).
    """
    try:
        # Prepare Energy Data (Daily Sum)
        energy_hourly = result.hourly_energy.data
        energy_daily = energy_hourly["kWh_mean"].resample("D").sum()
        
    # Prepare Weather Data (Daily Mean)
    # Ensure we have the same timeframe
        
        # Resample weather to daily mean if it's hourly
        weather_daily = weather_df.resample("D").mean()
        
        # Align all data
        # We use the intersection of available dates
        valid_dates = energy_daily.index.intersection(weather_daily.index)
        
        if valid_dates.empty:
            print("Warning: No overlapping dates for daily profile plot.")
            return

        energy_subset = energy_daily.loc[valid_dates]
        weather_subset = weather_daily.loc[valid_dates]
        
        # Create Plot with 3 Subplots
        fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(14, 12), sharex=True)
        
        # Plot 1: Energy Consumption
        ax1.plot(energy_subset.index, energy_subset, color='tab:blue', linewidth=1)
        ax1.set_ylabel('Energy Consumption (kWh)', color='tab:blue', fontsize=10)
        ax1.set_title('Daily Energy Consumption vs Weather Conditions (2006-2025)', fontsize=14)
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Temperature
        if "T2M" in weather_subset.columns:
            ax2.plot(weather_subset.index, weather_subset["T2M"], color='tab:red', linewidth=1)
            ax2.set_ylabel('Temperature (°C)', color='tab:red', fontsize=10)
            ax2.grid(True, alpha=0.3)
        else:
            ax2.text(0.5, 0.5, "Temperature Data Missing", ha='center', va='center')

        # Plot 3: Humidity
        if "RH2M" in weather_subset.columns:
            ax3.plot(weather_subset.index, weather_subset["RH2M"], color='tab:green', linewidth=1)
            ax3.set_ylabel('Humidity (%)', color='tab:green', fontsize=10)
            ax3.set_xlabel('Date', fontsize=12)
            ax3.grid(True, alpha=0.3)
        else:
             ax3.text(0.5, 0.5, "Humidity Data (RH2M) Missing", ha='center', va='center')

        plt.savefig(output_dir / "daily_energy_weather_profile.png", dpi=300, bbox_inches='tight')
        plt.close()
        
    except Exception as e:
        print(f"Warning: Could not create daily profile plot: {e}")

def _save_correlation_plot(result: DisWeTResult, weather_df: pd.DataFrame, output_dir: Path) -> None:
    """Plot correlation between Temperature and Energy."""
    try:
        energy_df = result.hourly_energy.data
        
        # Align indices
        common_idx = energy_df.index.intersection(weather_df.index)
        if len(common_idx) == 0:
            return

        y_energy = energy_df.loc[common_idx, "kWh_mean"]
        x_temp = weather_df.loc[common_idx, "T2M"]
        
        plt.figure(figsize=(10, 8))
        sns.scatterplot(x=x_temp, y=y_energy, alpha=0.3, label="Hourly Data")

        # Add trend line
        sns.regplot(x=x_temp, y=y_energy, scatter=False, color="red", line_kws={"label": "Trend"})
        
        plt.title("Correlation: Temperature vs Energy Consumption")
        plt.xlabel("Temperature (T2M) [°C]")
        plt.ylabel("Energy Consumption (kWh)")
        
        # Set X-axis limit as requested (0-40)
        plt.xlim(0, 40)
        
        plt.legend()
        plt.savefig(output_dir / "weather_energy_correlation.png", dpi=300, bbox_inches='tight')
        plt.close()
    except Exception as e:
        print(f"Warning: Could not create correlation plot: {e}")


def _save_tables(result: DisWeTResult, output_dir: Path) -> None:
    """Save result dataframes to CSV."""
    # Hourly Energy
    hourly_df = result.hourly_energy.data.copy()
    hourly_df.to_csv(output_dir / "hourly_energy.csv")
    
    # Impact Summary as CSV (single row)
    impact_dict = result.impact.to_dict()
    pd.DataFrame([impact_dict]).to_csv(output_dir / "impact_summary.csv", index=False)
    
    # Uncertainty Parameters as CSV
    if hasattr(result, "uncertainty_params") and result.uncertainty_params:
        pd.DataFrame(result.uncertainty_params).to_csv(output_dir / "uncertainty_params.csv", index=False)


def _save_plots(result: DisWeTResult, output_dir: Path) -> None:
    """Generate and save visualization plots."""
    df = result.hourly_energy.data
    
    # Setup plot style for publication
    sns.set_theme(style="whitegrid", context="paper", font_scale=1.2)
    
    # Plot 1: Hourly Energy Time Series with Confidence Intervals
    plt.figure(figsize=(14, 7))
    
    # Plot Mean
    plt.plot(df.index, df["kWh_mean"], label="Mean Estimate (kWh)", color="#1f77b4", alpha=0.9, linewidth=1)
    
    # Plot Confidence Interval (Mean +/- Std)
    plt.fill_between(
        df.index, 
        df["kWh_mean"] - df["kWh_std"], 
        df["kWh_mean"] + df["kWh_std"], 
        color="#1f77b4", 
        alpha=0.3, 
        label="Confidence Interval (±1σ)"
    )
    
    # Add intervention line if available in future (placeholder logic)
    # plt.axvline(intervention_date, color='red', linestyle='--', label='Intervention')

    plt.title("Hourly Energy Consumption: Probabilistic Estimation", fontsize=16, fontweight='bold', pad=15)
    plt.xlabel("Timeline", fontsize=12)
    plt.ylabel("Energy Consumption (kWh)", fontsize=12)
    plt.legend(loc="upper right", frameon=True)
    plt.grid(True, alpha=0.3, linestyle='--')
    
    # Save with high resolution
    plt.savefig(output_dir / "hourly_energy_plot.png", dpi=300, bbox_inches='tight')
    plt.close()
    
    # Plot 2: Daily Aggregation
    daily = df["kWh_mean"].resample("D").sum()
    plt.figure(figsize=(14, 7))
    plt.plot(daily.index, daily, color="#2ca02c", linewidth=1.5)
    plt.title("Daily Total Energy Consumption", fontsize=16, fontweight='bold', pad=15)
    plt.xlabel("Date", fontsize=12)
    plt.ylabel("Total Energy (kWh/day)", fontsize=12)
    plt.grid(True, alpha=0.3, linestyle='--')
    plt.savefig(output_dir / "daily_energy_plot.png", dpi=300, bbox_inches='tight')
    plt.close()

    # Plot 3: Distribution of Hourly Energy (Histogram + KDE)
    plt.figure(figsize=(10, 6))
    sns.histplot(df["kWh_mean"], kde=True, color="#e377c2", bins=30, alpha=0.6)
    plt.title("Distribution of Hourly Energy Consumption", fontsize=16, fontweight='bold', pad=15)
    plt.xlabel("Energy Consumption (kWh)", fontsize=12)
    plt.ylabel("Frequency", fontsize=12)
    plt.grid(True, alpha=0.3, linestyle='--')
    plt.savefig(output_dir / "energy_distribution_plot.png", dpi=300, bbox_inches='tight')
    plt.close()


def _save_summary(result: DisWeTResult, output_dir: Path) -> None:
    """Save JSON summary."""
    with open(output_dir / "result_summary.json", "w") as f:
        json.dump(result.to_dict(), f, indent=2)


def plot_tornado_chart(tornado_data: list[tuple[str, float, float]], output_path: Path) -> None:
    """
    Plot Tornado Chart for Uncertainty Decomposition.
    
    Args:
        tornado_data: List of tuples (parameter_name, delta_value, change_percent)
        output_path: Path to save the plot
    """
    if not tornado_data:
        return

    # Sort by absolute impact
    data = sorted(tornado_data, key=lambda x: abs(x[2]), reverse=True)
    
    labels = [f"{p} (+{d})" for p, d, _ in data]
    changes = np.array([c for _, _, c in data], dtype=float)
    colors = ["#d62728" if c < 0 else "#2ca02c" for c in changes]
    
    y = np.arange(len(labels))
    plt.figure(figsize=(10, max(6, 0.5 * len(labels))))
    plt.barh(y, changes, color=colors)
    plt.yticks(y, labels)
    plt.xlabel("% Change in Reduction Ratio")
    plt.title("Uncertainty Decomposition: Tornado Chart", fontsize=14, fontweight='bold')
    
    # Add value labels
    for i, v in enumerate(changes):
        offset = 1 if v >= 0 else -1
        # Adjust offset based on magnitude for better visibility
        if abs(v) < 5:
            offset = 0.5 if v >= 0 else -0.5
        
        plt.text(v + offset, i, f"{v:.2f}%", va="center", ha="left" if v >= 0 else "right")
    
    plt.axvline(0, color="black", linewidth=0.8)
    plt.grid(axis='x', linestyle='--', alpha=0.3)
    
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(output_path, dpi=300, bbox_inches="tight")
    except Exception as e:
        print(f"Warning: Could not save tornado chart: {e}")
    finally:
        plt.close()
