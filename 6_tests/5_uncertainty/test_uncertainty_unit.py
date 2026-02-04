
import pytest
from diswet.core.uncertainty import CascadedUncertaintyFramework, UncertaintyParam

def test_register_uncertainty_valid():
    fw = CascadedUncertaintyFramework()
    fw.register_uncertainty(
        name="test_param",
        stage=CascadedUncertaintyFramework.STAGE_MODEL,
        category=CascadedUncertaintyFramework.CATEGORY_ALEATORY,
        distribution="normal",
        mean=0.0,
        std=1.0
    )
    assert len(fw.get_uncertainties()) == 1
    param = fw.get_uncertainties()[0]
    assert param.name == "test_param"
    assert param.std == 1.0

def test_register_uncertainty_invalid_std():
    fw = CascadedUncertaintyFramework()
    with pytest.raises(ValueError, match="Standard deviation cannot be negative"):
        fw.register_uncertainty(
            name="test_bad_std",
            stage="model",
            category="aleatory",
            distribution="normal",
            mean=0.0,
            std=-0.5
        )

def test_register_uncertainty_invalid_distribution():
    fw = CascadedUncertaintyFramework()
    with pytest.raises(ValueError, match="Unsupported distribution"):
        fw.register_uncertainty(
            name="test_bad_dist",
            stage="model",
            category="aleatory",
            distribution="invalid_dist",
            mean=0.0,
            std=1.0
        )
