"""
Visualization and export module for DisWeT results.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

try:
    from .models import DisWeTResult
except ImportError:
    from models import DisWeTResult

def save_results(result: DisWeTResult, output_dir: Path, weather_df: pd.DataFrame | None = None) -> None:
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
        common_idx = energy_daily.index.intersection(weather_df.index.normalize().unique())
        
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

        plt.tight_layout()
        plt.savefig(output_dir / "daily_energy_weather_profile.png", dpi=300)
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
        plt.tight_layout()
        plt.savefig(output_dir / "weather_energy_correlation.png", dpi=300)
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


def _save_plots(result: DisWeTResult, output_dir: Path) -> None:
    """Generate and save visualization plots."""
    df = result.hourly_energy.data
    
    # Setup plot style
    sns.set_theme(style="whitegrid")
    
    # Plot 1: Hourly Energy Time Series
    plt.figure(figsize=(12, 6))
    plt.plot(df.index, df["kWh_mean"], label="Mean Energy (kWh)", color="blue", alpha=0.7)
    plt.fill_between(
        df.index, 
        df["kWh_mean"] - df["kWh_std"], 
        df["kWh_mean"] + df["kWh_std"], 
        color="blue", 
        alpha=0.2, 
        label="Std Dev"
    )
    plt.title("Estimated Hourly Energy Consumption")
    plt.xlabel("Time")
    plt.ylabel("Energy (kWh)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "hourly_energy_plot.png", dpi=300)
    plt.close()
    
    # Plot 2: Daily Aggregation
    daily = df["kWh_mean"].resample("D").sum()
    plt.figure(figsize=(12, 6))
    plt.plot(daily.index, daily, color="green")
    plt.title("Daily Total Energy Consumption")
    plt.xlabel("Date")
    plt.ylabel("Total Energy (kWh)")
    plt.tight_layout()
    plt.savefig(output_dir / "daily_energy_plot.png", dpi=300)
    plt.close()


def _save_summary(result: DisWeTResult, output_dir: Path) -> None:
    """Save JSON summary."""
    with open(output_dir / "result_summary.json", "w") as f:
        json.dump(result.to_dict(), f, indent=2)
