from fpdf import FPDF
from pathlib import Path
from ..core.models import DisWeTResult
from ..analysis.sensitivity import SensitivityResult

class PDFReport(FPDF):
    def header(self):
        self.set_font('helvetica', 'B', 15)
        self.cell(0, 10, 'DisWeT Analysis Report', 0, 1, 'C')
        self.ln(10)

    def footer(self):
        self.set_y(-15)
        self.set_font('helvetica', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

def generate_report(result: DisWeTResult, sensitivity: SensitivityResult | None, output_path: Path, plots: list[Path] = None, qc_plots: list[Path] = None):
    pdf = PDFReport()
    pdf.add_page()
    
    # Title
    pdf.set_font("helvetica", size=14)
    pdf.cell(0, 10, txt="Disaggregated Weather-based Energy Tool", ln=1, align='C')
    pdf.set_font("helvetica", 'I', 10)
    pdf.cell(0, 6, txt="Scientific Analysis Report", ln=1, align='C')
    pdf.ln(10)

    # 0. Quality Control Summary
    if qc_plots:
        pdf.set_font("helvetica", 'B', 12)
        pdf.cell(0, 10, "1. Data Quality Control (QC)", ln=1)
        pdf.set_font("helvetica", size=10)
        pdf.cell(0, 5, "Pre-analysis validation of input weather data.", ln=1)
        pdf.ln(5)
        
        for plot in qc_plots:
            if plot.exists():
                pdf.image(str(plot), w=170)
                pdf.ln(5)
        pdf.ln(5)
    
    # 1. Impact Analysis Table
    pdf.set_font("helvetica", 'B', 12)
    pdf.cell(0, 10, "2. Impact Analysis Summary", ln=1)
    
    # Create a simple table look
    pdf.set_font("helvetica", size=10)
    col_width = 80
    row_height = 8
    
    data = [
        ("Metric", "Value"),
        ("Pre-Intervention Mean", f"{result.impact.pre_mean:.2f} kWh"),
        ("Post-Intervention Mean", f"{result.impact.post_mean:.2f} kWh"),
        ("Reduction Ratio", f"{result.impact.reduction_ratio:.4f} ({result.impact.reduction_ratio*100:.2f}%)"),
        ("Est. CO2 Avoided", f"{result.impact.co2_avoided_kg:,.2f} kg"),
        ("Est. Cost Savings", f"IDR {result.impact.cost_savings:,.2f}"),
        # Statistical Section
        ("Statistical Test", f"{result.impact.test_type}"),
        ("P-Value", f"{result.impact.p_value:.4e}"),
        ("Significant (p<0.05)?", "YES" if result.impact.is_significant else "NO"),
        ("95% Conf. Interval (Diff)", f"[{result.impact.confidence_interval[0]:.2f}, {result.impact.confidence_interval[1]:.2f}]" if result.impact.confidence_interval else "N/A")
    ]
    
    for i, (metric, value) in enumerate(data):
        if i == 0:
            pdf.set_font("helvetica", 'B', 10)
            pdf.set_fill_color(230, 230, 230) # Light gray for header
            pdf.cell(col_width, row_height, metric, border=1, fill=True)
            pdf.cell(col_width, row_height, value, border=1, ln=1, fill=True)
        else:
            pdf.set_font("helvetica", size=10)
            pdf.cell(col_width, row_height, metric, border=1)
            pdf.cell(col_width, row_height, value, border=1, ln=1)
    
    # 2. Sensitivity Analysis
    if sensitivity:
        pdf.ln(10)
        pdf.set_font("helvetica", 'B', 12)
        pdf.cell(0, 10, "2. Sensitivity Analysis", ln=1)
        
        pdf.set_font("helvetica", size=10)
        
        sens_data = [
            ("Parameter Tested", f"{sensitivity.parameter} (+{sensitivity.delta} unit)"),
            ("Baseline Reduction", f"{sensitivity.baseline_reduction:.4f}"),
            ("Perturbed Reduction", f"{sensitivity.perturbed_reduction:.4f}"),
            ("Impact Change", f"{sensitivity.change_pct:.2f}%")
        ]
        
        for i, (metric, value) in enumerate(sens_data):
            if i == 0:
                 # Header style for first row if we want, but this is a list. 
                 # Let's just make the first column bold for this table style
                 pdf.set_font("helvetica", 'B', 10)
                 pdf.cell(col_width, row_height, metric, border=1, fill=True) # reuse gray
                 pdf.set_font("helvetica", size=10)
                 pdf.cell(col_width, row_height, value, border=1, ln=1)
            else:
                 pdf.cell(col_width, row_height, metric, border=1)
                 pdf.cell(col_width, row_height, value, border=1, ln=1)

    # 3. Uncertainty Parameters
    if hasattr(result, "uncertainty_params") and result.uncertainty_params:
        pdf.ln(10)
        pdf.set_font("helvetica", 'B', 12)
        pdf.cell(0, 10, "3. Uncertainty Parameters", ln=1)
        
        pdf.set_font("helvetica", size=9)
        # Headers
        headers = ["Name", "Stage", "Category", "Dist", "Mean", "Std"]
        widths = [50, 25, 25, 25, 20, 20]
        
        pdf.set_fill_color(230, 230, 230)
        pdf.set_font("helvetica", 'B', 9)
        for h, w in zip(headers, widths):
            pdf.cell(w, 8, h, border=1, fill=True)
        pdf.ln()
        
        pdf.set_font("helvetica", size=9)
        for param in result.uncertainty_params:
            # param is a dict
            name = str(param.get("name", "")).replace("_", " ").title()
            # Truncate if too long
            if len(name) > 25:
                name = name[:22] + "..."
            
            pdf.cell(widths[0], 8, name, border=1)
            pdf.cell(widths[1], 8, str(param.get("stage", "")), border=1)
            pdf.cell(widths[2], 8, str(param.get("category", "")), border=1)
            pdf.cell(widths[3], 8, str(param.get("distribution", "")), border=1)
            pdf.cell(widths[4], 8, f"{param.get('mean', 0):.4f}", border=1)
            pdf.cell(widths[5], 8, f"{param.get('std', 0):.4f}", border=1)
            pdf.ln()

    # 4. Visualizations
    if plots:
        pdf.ln(10)
        pdf.set_font("helvetica", 'B', 12)
        pdf.cell(0, 10, "4. Visualizations", ln=1)
        
        for plot in plots:
            if plot.exists():
                # Add image, constraining width to fit page
                pdf.image(str(plot), w=170)
                pdf.ln(5)

    pdf.output(str(output_path))
