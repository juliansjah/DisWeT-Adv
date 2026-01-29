import argparse
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from fpdf import FPDF
from fpdf.enums import XPos, YPos

def setup_plotting():
    sns.set_theme(style="whitegrid")
    plt.rcParams["figure.figsize"] = (12, 6)

class QCReport(FPDF):
    def header(self):
        self.set_font('helvetica', 'B', 15)
        self.cell(0, 10, 'Weather Data Quality Control Report', new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('helvetica', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', new_x=XPos.RIGHT, new_y=YPos.TOP, align='C')

def generate_qc_pdf(file_path: str, stats: pd.Series, missing_info: dict, physical_info: dict, temporal_info: dict, plots: list[Path], output_path: Path):
    pdf = QCReport()
    pdf.add_page()
    
    # File Info
    pdf.set_font("helvetica", size=10)
    pdf.cell(0, 8, f"File: {file_path}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(0, 8, f"Date: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(5)

    # 1. Completeness
    pdf.set_font("helvetica", 'B', 12)
    pdf.cell(0, 10, "1. Completeness Check", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("helvetica", size=10)
    pdf.cell(0, 6, f"Total Rows: {missing_info['total']}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(0, 6, f"Missing Values: {missing_info['count']} ({missing_info['pct']:.2f}%)", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    if missing_info['pct'] > 5.0:
        pdf.set_text_color(255, 0, 0)
        pdf.cell(0, 6, "WARNING: Missing data exceeds 5%. Imputation might introduce bias.", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_text_color(0, 0, 0)
    else:
        pdf.set_text_color(0, 128, 0)
        pdf.cell(0, 6, "STATUS: Good.", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_text_color(0, 0, 0)
    pdf.ln(5)

    # 2. Physical Range
    pdf.set_font("helvetica", 'B', 12)
    pdf.cell(0, 10, "2. Physical Range Check", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("helvetica", size=10)
    pdf.cell(0, 6, f"Range Checked: {physical_info['min_limit']}C to {physical_info['max_limit']}C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    if physical_info['low_count'] > 0:
         pdf.set_text_color(255, 0, 0)
         pdf.cell(0, 6, f"WARNING: Found {physical_info['low_count']} values below {physical_info['min_limit']}C.", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    if physical_info['high_count'] > 0:
         pdf.set_text_color(255, 0, 0)
         pdf.cell(0, 6, f"WARNING: Found {physical_info['high_count']} values above {physical_info['max_limit']}C.", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    if physical_info['low_count'] == 0 and physical_info['high_count'] == 0:
        pdf.set_text_color(0, 128, 0)
        pdf.cell(0, 6, "STATUS: Pass (No physical outliers found).", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(5)

    # 3. Temporal Consistency
    pdf.set_font("helvetica", 'B', 12)
    pdf.cell(0, 10, "3. Temporal Consistency (Spike Detection)", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("helvetica", size=10)
    if temporal_info['spike_count'] > 0:
        pdf.set_text_color(255, 0, 0)
        pdf.cell(0, 6, f"WARNING: Found {temporal_info['spike_count']} suspicious jumps (> 5C/step).", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    else:
        pdf.set_text_color(0, 128, 0)
        pdf.cell(0, 6, "STATUS: Pass (No rapid fluctuations found).", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(5)

    # 4. Statistics
    pdf.set_font("helvetica", 'B', 12)
    pdf.cell(0, 10, "4. Statistical Summary", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("helvetica", size=10)
    
    # Table header
    col_width = 40
    pdf.set_fill_color(230, 230, 230)
    pdf.cell(col_width, 8, "Metric", border=1, new_x=XPos.RIGHT, new_y=YPos.TOP, align='C', fill=True)
    pdf.cell(col_width, 8, "Value", border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C', fill=True)
    
    for idx, val in stats.items():
        pdf.cell(col_width, 8, str(idx), border=1)
        pdf.cell(col_width, 8, f"{val:.2f}", border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(5)

    # 5. Visualizations
    pdf.add_page()
    pdf.set_font("helvetica", 'B', 12)
    pdf.cell(0, 10, "5. Visualizations", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    for plot in plots:
        if plot.exists():
            pdf.image(str(plot), w=170)
            pdf.ln(10)

    pdf.output(str(output_path))
    print(f"QC PDF Report generated: {output_path}")

def check_weather_data(file_path: str, output_dir: str = "qc_output"):
    """
    Melakukan pemeriksaan Quality Control (QC) komprehensif pada data cuaca.
    Standar ilmiah untuk data meteorologi.
    """
    print(f"Starting Quality Control for: {file_path}")
    path = Path(file_path)
    out_path = Path(output_dir)
    out_path.mkdir(exist_ok=True)

    # 1. Load Data
    try:
        if path.suffix in ['.xls', '.xlsx']:
            df = pd.read_excel(path)
        else:
            df = pd.read_csv(path)
            
        # Standardize columns
        if 'suhu_jam' in df.columns and 'T2M' not in df.columns:
            df.rename(columns={'suhu_jam': 'T2M'}, inplace=True)
            
        # Ensure T2M exists
        if 'T2M' not in df.columns:
            print("ERROR: Column 'T2M' (or 'suhu_jam') not found.")
            return
            
        # Handle Index if present as column or create default
        if 'timestamp' in df.columns:
            df.set_index('timestamp', inplace=True)
        elif 'date' in df.columns:
            df.set_index('date', inplace=True)
            
        # Convert index to datetime if possible, otherwise assume it's hourly sequential
        # Try to parse index if it's object
        try:
            df.index = pd.to_datetime(df.index)
        except Exception:
            print("WARNING: Index could not be converted to datetime. Temporal checks will be limited.")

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
