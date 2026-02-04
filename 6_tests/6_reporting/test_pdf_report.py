
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
import matplotlib.pyplot as plt
from diswet.reporting.pdf_report import generate_report, generate_qc_pdf
from diswet.core.models import DisWeTResult, InterventionImpact

@pytest.fixture
def mock_result():
    impact = InterventionImpact(
        reduction_ratio=0.4,
        pre_mean=1000.0,
        post_mean=600.0,
        co2_avoided_kg=500.0,
        cost_savings=1000000.0,
        p_value=0.001,
        test_type="t-test",
        is_significant=True,
        confidence_interval=(390.0, 410.0)
    )
    result = MagicMock(spec=DisWeTResult)
    result.impact = impact
    return result

@pytest.fixture
def mock_sensitivity():
    sensitivity = MagicMock()
    sensitivity.parameter = "T2M"
    sensitivity.delta = 1.0
    sensitivity.change_pct = 5.0
    sensitivity.baseline_reduction = 0.4
    sensitivity.perturbed_reduction = 0.42
    return sensitivity

def test_generate_report(tmp_path, mock_result, mock_sensitivity):
    output_path = tmp_path / "test_report.pdf"
    plots = [tmp_path / "plot1.png", tmp_path / "plot2.png"]
    
    # Create dummy plots
    for p in plots:
        plt.figure()
        plt.plot([0, 1], [0, 1])
        plt.title("Test Plot")
        plt.savefig(p)
        plt.close()
        
    generate_report(mock_result, mock_sensitivity, output_path, plots)
    
    assert output_path.exists()
    assert output_path.stat().st_size > 0

def test_generate_qc_pdf(tmp_path):
    output_path = tmp_path / "test_qc.pdf"
    plots = [tmp_path / "qc_plot1.png"]
    for p in plots:
        plt.figure()
        plt.plot([0, 1], [0, 1])
        plt.title("QC Plot")
        plt.savefig(p)
        plt.close()
        
    stats = MagicMock()
    stats.items.return_value = [("mean", 25.0), ("std", 1.0)]
    
    missing_info = {'total': 100, 'count': 0, 'pct': 0.0}
    physical_info = {'min_limit': -10, 'max_limit': 50, 'low_count': 0, 'high_count': 0}
    temporal_info = {'spike_count': 0}
    
    generate_qc_pdf("test_file.xlsx", stats, missing_info, physical_info, temporal_info, plots, output_path)
    
    assert output_path.exists()
