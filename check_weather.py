import argparse
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Add project root to path to allow imports
project_root = Path(__file__).parent.absolute()
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from diswet.io.readers import load_weather_data
    from diswet.reporting.pdf_report import generate_qc_pdf
except ImportError:
    print("CRITICAL: Could not import diswet modules. Please check installation.")
    sys.exit(1)

def setup_plotting():
    sns.set_theme(style="whitegrid")
    plt.rcParams["figure.figsize"] = (12, 6)

def check_weather_data(file_path: str, output_dir: str = "results_analysis/qc"):
    """
    Melakukan pemeriksaan Quality Control (QC) komprehensif pada data cuaca.
    Standar ilmiah untuk data meteorologi.
    """
    print(f"Starting Quality Control for: {file_path}")
    path = Path(file_path)
    
    if not path.exists():
        print(f"\nCRITICAL ERROR: File '{file_path}' not found.")
        print("-" * 50)
        print("Available Excel files in current directory:")
        found_any = False
        for f in Path('.').glob('*.xlsx'):
            if not f.name.startswith('~$'):  # Ignore temp files
                print(f"  • \"{f.name}\"")
                found_any = True
        
        if not found_any:
            print("  (No .xlsx files found)")
        print("-" * 50)
        print("Tip: Use quotes for filenames with spaces, e.g., \"File Name.xlsx\"")
        return

    out_path = Path(output_dir)
    out_path.mkdir(exist_ok=True)

    # 1. Load Data
    try:
        print("Using DisWeT Robust Loader...")
        df = load_weather_data(path)
    except Exception as e:
        print(f"CRITICAL ERROR loading file: {e}")
        return

    total_rows = len(df)
    print(f"Loaded {total_rows} rows.")

    # 2. Completeness Check (Missing Values)
    missing_count = df['T2M'].isna().sum()
    missing_pct = (missing_count / total_rows) * 100
    print(f"\n[1] Completeness Check:")
    print(f"    Missing Values: {missing_count} ({missing_pct:.2f}%)")
    
    missing_info = {
        'total': total_rows,
        'count': missing_count,
        'pct': missing_pct
    }
    
    if missing_pct > 5.0:
        print("    WARNING: Missing data exceeds 5%. Imputation might introduce bias.")
    else:
        print("    STATUS: Good.")

    # 3. Physical Range Check (Validasi Fisik)
    # Asumsi suhu bumi wajar: -60C sampai 60C (bisa disesuaikan dengan lokasi studi)
    MIN_PHYSICAL = -10
    MAX_PHYSICAL = 50
    
    outliers_low = df[df['T2M'] < MIN_PHYSICAL]
    outliers_high = df[df['T2M'] > MAX_PHYSICAL]
    
    physical_info = {
        'min_limit': MIN_PHYSICAL,
        'max_limit': MAX_PHYSICAL,
        'low_count': len(outliers_low),
        'high_count': len(outliers_high)
    }
    
    print(f"\n[2] Physical Range Check ({MIN_PHYSICAL}C to {MAX_PHYSICAL}C):")
    if not outliers_low.empty:
        print(f"    WARNING: Found {len(outliers_low)} values below {MIN_PHYSICAL}C.")
        print(f"    Example: {outliers_low['T2M'].head().to_dict()}")
    if not outliers_high.empty:
        print(f"    WARNING: Found {len(outliers_high)} values above {MAX_PHYSICAL}C.")
        print(f"    Example: {outliers_high['T2M'].head().to_dict()}")
    
    if outliers_low.empty and outliers_high.empty:
        print("    STATUS: Pass (No physical outliers found).")

    # 4. Spike Detection (Rapid Fluctuations)
    # Perubahan suhu > 5C dalam 1 jam sangat jarang terjadi
    df['delta'] = df['T2M'].diff().abs()
    spikes = df[df['delta'] > 5.0]
    
    temporal_info = {
        'spike_count': len(spikes)
    }
    
    print(f"\n[3] Temporal Consistency Check (Spike Detection > 5C/step):")
    if not spikes.empty:
        print(f"    WARNING: Found {len(spikes)} suspicious jumps.")
        print(f"    Example indices: {spikes.index[:5].tolist()}")
    else:
        print("    STATUS: Pass (No rapid fluctuations found).")

    # 5. Statistical Summary
    stats = df['T2M'].describe()
    print(f"\n[4] Statistical Summary:\n{stats}")

    # 6. Visualization
    print(f"\n[5] Generating QC Plots in '{out_path}'...")
    setup_plotting()
    
    plots = []
    
    # Histogram
    plt.figure()
    sns.histplot(df['T2M'], kde=True, bins=50)
    plt.title("Temperature Distribution (QC Check)")
    plt.xlabel("Temperature (C)")
    hist_path = out_path / "qc_histogram.png"
    plt.savefig(hist_path)
    plt.close()
    plots.append(hist_path)
    
    # Time Series (sample if too long)
    plt.figure()
    if total_rows > 2000:
        # Plot last 2000 points for visibility or resample
        df['T2M'].tail(2000).plot()
        plt.title("Temperature Time Series (Last 2000 points)")
    else:
        df['T2M'].plot()
        plt.title("Temperature Time Series")
    plt.ylabel("Temperature (C)")
    ts_path = out_path / "qc_timeseries.png"
    plt.savefig(ts_path)
    plt.close()
    plots.append(ts_path)
    
    print("Done. QC Report Complete.")
    
    # 7. Generate PDF Report
    pdf_path = out_path / "QC_Report_Weather.pdf"
    generate_qc_pdf(file_path, stats, missing_info, physical_info, temporal_info, plots, pdf_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Weather Data Quality Control (QC) Tool")
    parser.add_argument("file", nargs="?", default="Input Data Cuaca 2006_2025.xlsx", help="Path to weather data file")
    args = parser.parse_args()
    
    check_weather_data(args.file)
