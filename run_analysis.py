
import pandas as pd
import logging
from pathlib import Path
import sys

# Add project root to path to allow imports
project_root = Path(__file__).parent.absolute()
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    import check_weather
    from diswet.core.diswet_engine import DisWeTConfig, DisWeTEngine
    from diswet.analysis.sensitivity import SensitivityAnalyzer, UncertaintyVisualization
    from diswet.reporting.pdf_report import generate_report
except ImportError:
    # If package is not installed, try to use local diswet folder
    sys.path.append(str(project_root))
    try:
        import check_weather
        from diswet.core.diswet_engine import DisWeTConfig, DisWeTEngine
        from diswet.analysis.sensitivity import SensitivityAnalyzer, UncertaintyVisualization
        from diswet.reporting.pdf_report import generate_report
    except ImportError as e:
        print(f"CRITICAL: Could not import DisWeT modules. {e}")
        sys.exit(1)

def load_and_process_data():
    print("Loading data...")
    
    # 1. Load Weather Data
    weather_path = project_root / "Input Data Cuaca 2006_2025.xlsx"
    print(f"Reading {weather_path}...")
    weather_df = pd.read_excel(weather_path)
    
    # Create datetime index for weather
    weather_df['datetime'] = pd.to_datetime(
        weather_df[['YEAR', 'MO', 'DY', 'HR']].rename(
            columns={'YEAR': 'year', 'MO': 'month', 'DY': 'day', 'HR': 'hour'}
        )
    )
    weather_df.set_index('datetime', inplace=True)
    
    # Handle column renaming (Indonesian -> Standard DisWeT)
    if 'suhu_jam' in weather_df.columns and 'T2M' not in weather_df.columns:
        print("Mapping 'suhu_jam' to 'T2M'...")
        weather_df.rename(columns={'suhu_jam': 'T2M'}, inplace=True)
        
    # Ensure T2M exists
    if 'T2M' not in weather_df.columns:
        raise ValueError(f"Weather data missing 'T2M' column. Available columns: {list(weather_df.columns)}")
    
    # Clean weather data (handle missing values like -999)
    # NOTE: We DO NOT interpolate here anymore. The Engine handles interpolation 
    # and performs Gap Checks on raw data.
    print("Cleaning weather data (removing -999 values)...")
    cols_to_clean = ['T2M', 'RH2M']
    for col in cols_to_clean:
        if col in weather_df.columns:
            # Replace values < -100 with NaN
            weather_df[col] = weather_df[col].where(weather_df[col] > -100, float('nan'))
            
    print(f"Weather data loaded: {len(weather_df)} rows")

    # 2. Load Consumption Data
    energy_path = project_root / "Input Data Konsumsi 2006_2025.xlsx"
    fallback_path = project_root / "Input_Data_Konsumsi_CORRECTED.xlsx"
    
    print(f"Reading {energy_path}...")
    energy_df = pd.read_excel(energy_path)
    
    # Check if this is actually a weather file (common user error)
    if 'Tahun' not in energy_df.columns and 'YEAR' in energy_df.columns:
        print(f"WARNING: {energy_path.name} appears to be a weather file (contains 'YEAR' but not 'Tahun').")
        
        if fallback_path.exists():
            print(f"Attempting to use corrected file: {fallback_path.name}...")
            energy_df = pd.read_excel(fallback_path)
        else:
            raise ValueError(f"File {energy_path.name} is invalid (looks like weather data) and no corrected file found.")

    # Create datetime index for energy (monthly start)
    energy_df['day'] = 1
    energy_df['datetime'] = pd.to_datetime(
        energy_df[['Tahun', 'MO', 'day']].rename(
            columns={'Tahun': 'year', 'MO': 'month'}
        )
    )
    energy_df.set_index('datetime', inplace=True)
    
    # Rename kWh column
    if 'kWh PLN' in energy_df.columns:
        energy_df.rename(columns={'kWh PLN': 'kWh'}, inplace=True)
    
    if 'kWh' not in energy_df.columns:
        raise ValueError("Energy data missing 'kWh' (or 'kWh PLN') column")
        
    print(f"Energy data loaded: {len(energy_df)} rows")
    print(f"Energy Date Range: {energy_df.index.min()} to {energy_df.index.max()}")
    
    return weather_df, energy_df

def main():
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger("DisWeT-Run")
    
    try:
        weather, energy = load_and_process_data()
        
        # Configuration
        intervention_date = pd.Timestamp("2020-03-01") 
        results_dir = project_root / "results_analysis"
        results_dir.mkdir(exist_ok=True)
        
        # --- Phase 0: Quality Control (QC) ---
        print("\n--- Phase 0: Data Quality Control (QC) ---")
        qc_dir = results_dir / "qc"
        qc_dir.mkdir(exist_ok=True)
        
        weather_path = project_root / "Input Data Cuaca 2006_2025.xlsx"
        print(f"Running QC on {weather_path}...")
        check_weather.check_weather_data(str(weather_path), str(qc_dir))
        
        qc_plots = [
            qc_dir / "qc_histogram.png",
            qc_dir / "qc_timeseries.png"
        ]
        
        config = DisWeTConfig(
            intervention_date=intervention_date,
            results_dir=results_dir,
            monte_carlo_iter=1000,
            random_seed=42
        )
        
        engine = DisWeTEngine(config, logger)
        
        print("\n--- Phase 1: Core Analysis ---")
        result = engine.run(weather, energy)
        
        print("\n--- Phase 2: Sensitivity Analysis ---")
        sensitivity_result = None
        if SensitivityAnalyzer:
            analyzer = SensitivityAnalyzer(engine)
            # Test sensitivity to +1.0 degree Celsius temperature increase
            sensitivity_result = analyzer.run(weather, energy, parameter="T2M", delta=1.0)
        
        print("\n--- Phase 2b: Uncertainty Visualization ---")
        try:
            viz = UncertaintyVisualization(engine)
            param_deltas = {}
            if "T2M" in weather.columns:
                param_deltas["T2M"] = 1.0
            if "RH2M" in weather.columns:
                param_deltas["RH2M"] = 5.0
            if param_deltas:
                out_pdf = results_dir / "uncertainty_decomposition.pdf"
                viz.plot_tornado_chart(weather, energy, param_deltas, out_pdf)
        except Exception as e:
            logger.warning(f"Could not generate tornado chart: {e}")
        
        print("\n--- Phase 3: Automated Reporting ---")
        if generate_report:
            report_path = results_dir / "DisWeT_Analysis_Report.pdf"
            print(f"Generating PDF report at {report_path}...")
            
            # Collect plots
            plots = [
                results_dir / "hourly_energy_plot.png",
                results_dir / "energy_distribution_plot.png",
                results_dir / "daily_energy_plot.png",
                results_dir / "weather_energy_correlation.png",
                results_dir / "monthly_energy_timeseries.png",
                results_dir / "monthly_energy_distribution_boxplot.png"
            ]
            
            generate_report(result, sensitivity_result, report_path, plots, qc_plots)
            print("Report generated successfully.")
        
        print("\nAnalysis Complete!")
        print(f"Results saved to: {results_dir.absolute()}")
        print("\nImpact Summary:")
        print(result.impact.to_dict())
        
    except Exception as e:
        logger.error(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
