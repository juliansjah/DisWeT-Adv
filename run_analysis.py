
import pandas as pd
import logging
from pathlib import Path
import sys

# Suppress verbose matplotlib logs
logging.getLogger('matplotlib').setLevel(logging.WARNING)
logging.getLogger('matplotlib.category').setLevel(logging.WARNING)

# Add project root to path to allow imports
project_root = Path(__file__).parent.absolute()
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    import check_weather
    from diswet.core.diswet_engine import DisWeTConfig, DisWeTEngine
    from diswet.analysis.sensitivity import SensitivityAnalyzer
    from diswet.core.visualization import plot_tornado_chart
    from diswet.reporting.pdf_report import generate_report
    from diswet.io.readers import load_weather_data, load_energy_data
except ImportError:
    # If package is not installed, try to use local diswet folder
    sys.path.append(str(project_root))
    try:
        import check_weather
        from diswet.core.diswet_engine import DisWeTConfig, DisWeTEngine
        from diswet.analysis.sensitivity import SensitivityAnalyzer
        from diswet.core.visualization import plot_tornado_chart
        from diswet.reporting.pdf_report import generate_report
        from diswet.io.readers import load_weather_data, load_energy_data
    except ImportError as e:
        print(f"CRITICAL: Could not import DisWeT modules. {e}")
        sys.exit(1)

def load_and_process_data():
    print("Loading data...")
    
    # 1. Load Weather Data
    # Prioritize Fixed data if available
    weather_path_fixed = project_root / "Input Data Cuaca 2006_2025_Fixed.xlsx"
    weather_path_orig = project_root / "Input Data Cuaca 2006_2025.xlsx"
    
    if weather_path_fixed.exists():
        weather_path = weather_path_fixed
        print(f"Reading FIXED weather data: {weather_path}...")
    else:
        weather_path = weather_path_orig
        print(f"Reading original weather data: {weather_path}...")
        
    # Use robust loader from diswet.io
    try:
        weather_df = load_weather_data(weather_path)
    except Exception as e:
        print(f"ERROR loading weather data: {e}")
        sys.exit(1)
            
    print(f"Weather data loaded: {len(weather_df)} rows")

    # 2. Load Consumption Data
    energy_path = project_root / "Input Data Konsumsi 2006_2025.xlsx"
    fallback_path = project_root / "Input_Data_Konsumsi_CORRECTED.xlsx"
    
    target_energy_path = energy_path
    if not energy_path.exists() and fallback_path.exists():
        target_energy_path = fallback_path
        print(f"Using fallback energy file: {target_energy_path}...")
    
    print(f"Reading {target_energy_path}...")
    
    try:
        energy_df = load_energy_data(target_energy_path)
    except Exception as e:
        # Fallback logic if first attempt fails (e.g. invalid format)
        if target_energy_path == energy_path and fallback_path.exists():
             print(f"First attempt failed. Trying fallback: {fallback_path}...")
             try:
                 energy_df = load_energy_data(fallback_path)
             except Exception as e2:
                 print(f"ERROR loading energy data: {e2}")
                 sys.exit(1)
        else:
             print(f"ERROR loading energy data: {e}")
             sys.exit(1)
        
    print(f"Energy data loaded: {len(energy_df)} rows")
    print(f"Energy Date Range: {energy_df.index.min()} to {energy_df.index.max()}")
    
    return weather_df, energy_df, weather_path

def main():
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger("DisWeT-Run")
    
    try:
        weather, energy, weather_path = load_and_process_data()
        
        # Configuration
        intervention_date = pd.Timestamp("2016-01-01") 
        results_dir = project_root / "results_analysis"
        results_dir.mkdir(exist_ok=True)
        
        # --- Phase 0: Quality Control (QC) ---
        print("\n--- Phase 0: Data Quality Control (QC) ---")
        qc_dir = results_dir / "qc"
        qc_dir.mkdir(exist_ok=True)
        
        print(f"Running QC on {weather_path}...")
        check_weather.check_weather_data(str(weather_path), str(qc_dir))
        
        qc_plots = [
            qc_dir / "qc_histogram.png",
            qc_dir / "qc_timeseries.png"
        ]
        
        config = DisWeTConfig(
            intervention_date=intervention_date,
            results_dir=results_dir,
            monte_carlo_iter=10000,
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
            sensitivity_result = analyzer.run(weather, energy, parameter="T2M", delta=1.0, baseline_result=result)
        
        print("\n--- Phase 2b: Uncertainty Visualization ---")
        try:
            param_deltas = {}
            if "T2M" in weather.columns:
                param_deltas["T2M"] = 1.0
            if "RH2M" in weather.columns:
                param_deltas["RH2M"] = 5.0
                
            if param_deltas and SensitivityAnalyzer:
                # 1. Calculate sensitivity data
                analyzer = SensitivityAnalyzer(engine)
                tornado_data = analyzer.run_tornado_analysis(weather, energy, param_deltas, baseline_result=result)
                
                # 2. Plot Tornado Chart
                out_pdf = results_dir / "uncertainty_decomposition.pdf"
                plot_tornado_chart(tornado_data, out_pdf)
                print(f"Tornado chart saved to {out_pdf}")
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
