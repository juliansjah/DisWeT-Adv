
import pandas as pd
from pathlib import Path
from fpdf import FPDF
from fpdf.enums import XPos, YPos

class AnalysisReport(FPDF):
    def header(self):
        self.set_font('helvetica', 'B', 15)
        self.cell(0, 10, 'DisWeT Analysis Report', new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('helvetica', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', new_x=XPos.RIGHT, new_y=YPos.TOP, align='C')

def generate_report(result, sensitivity_result, output_path: Path, plots: list[Path], qc_plots: list[Path] = None):
    """
    Generate comprehensive DisWeT Analysis Report.
    """
    pdf = AnalysisReport()
    
    # --- PAGE 1: Executive Summary ---
    pdf.add_page()
    pdf.set_font("helvetica", size=10)
    pdf.cell(0, 8, f"Date: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(5)
    
    # Impact Summary
    pdf.set_font("helvetica", 'B', 14)
    pdf.cell(0, 10, "1. Impact Analysis Summary", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    impact = result.impact
    
    pdf.set_font("helvetica", size=11)
    # Key Metrics Box
    pdf.set_fill_color(240, 240, 240)
    pdf.rect(10, pdf.get_y(), 190, 40, 'F')
    pdf.set_y(pdf.get_y() + 5)
    
    pdf.set_font("helvetica", 'B', 12)
    pdf.cell(95, 8, f"Reduction Ratio: {impact.reduction_ratio:.2%}", new_x=XPos.RIGHT, new_y=YPos.TOP, align='L')
    pdf.cell(95, 8, f"Status: {'SIGNIFICANT' if impact.is_significant else 'Not Significant'}", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='L')
    
    pdf.cell(95, 8, f"Pre-Intervention Mean: {impact.pre_mean:.2f} kWh", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(95, 8, f"Post-Intervention Mean: {impact.post_mean:.2f} kWh", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    pdf.cell(95, 8, f"CO2 Avoided: {impact.co2_avoided_kg:.1f} kg", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(95, 8, f"Cost Savings: IDR {impact.cost_savings:,.0f}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    pdf.ln(15)
    
    # Statistical Details
    pdf.set_font("helvetica", 'B', 12)
    pdf.cell(0, 8, "Statistical Validation", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("helvetica", size=10)
    pdf.cell(0, 6, f"Test Type: {impact.test_type}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.cell(0, 6, f"P-Value: {impact.p_value:.5f} ({'< 0.05' if impact.is_significant else '> 0.05'})", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    if impact.confidence_interval:
        pdf.cell(0, 6, f"95% Confidence Interval (Diff): [{impact.confidence_interval[0]:.2f}, {impact.confidence_interval[1]:.2f}]", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    pdf.ln(5)
    
    # Sensitivity
    if sensitivity_result:
        pdf.set_font("helvetica", 'B', 12)
        pdf.cell(0, 8, "Sensitivity Analysis", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("helvetica", size=10)
        pdf.cell(0, 6, f"Parameter Tested: {sensitivity_result.parameter} (+{sensitivity_result.delta})", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.cell(0, 6, f"Impact Change: {sensitivity_result.change_pct:+.2f}% (from {sensitivity_result.baseline_reduction:.2%} to {sensitivity_result.perturbed_reduction:.2%})", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(5)

    # --- PAGE 2: Visualizations ---
    pdf.add_page()
    pdf.set_font("helvetica", 'B', 14)
    pdf.cell(0, 10, "2. Analysis Visualizations", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    for plot in plots:
        if plot.exists():
            # Check if space is sufficient, else add page
            if pdf.get_y() > 200:
                pdf.add_page()
            
            try:
                pdf.image(str(plot), w=170)
                pdf.ln(5)
            except Exception as e:
                print(f"Error adding image {plot}: {e}")

    # --- PAGE 3: QC Appendix ---
    if qc_plots:
        pdf.add_page()
        pdf.set_font("helvetica", 'B', 14)
        pdf.cell(0, 10, "Appendix: Input Data Quality Control", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        
        for plot in qc_plots:
            if plot.exists():
                 if pdf.get_y() > 200:
                    pdf.add_page()
                 try:
                    pdf.image(str(plot), w=170)
                    pdf.ln(5)
                 except Exception:
                     pass

    try:
        pdf.output(str(output_path))
        print(f"PDF Report generated: {output_path}")
    except Exception as e:
        print(f"Error saving PDF: {e}")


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
