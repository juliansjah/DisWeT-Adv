import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from diswet.core.models import (
    DisWeTResult,
    HourlyEnergyResult,
    InterventionImpact,
)
from diswet.io import write_result_to_json

# ============================ FIXTURES ============================


@pytest.fixture
def diswet_result() -> DisWeTResult:
    idx = pd.date_range("2020-01-01", periods=24, freq="h")

    hourly = HourlyEnergyResult(
        pd.DataFrame(
            {
                "kWh_mean": np.random.rand(24),
                "kWh_std": np.random.rand(24),
            },
            index=idx,
        )
    )

    impact = InterventionImpact(
        reduction_ratio=0.15,
        pre_mean=100.0,
        post_mean=85.0,
    )

    result = DisWeTResult(hourly_energy=hourly, impact=impact)
    result.validate()

    return result


# ============================ TESTS ============================


def test_write_result_to_json_success(tmp_path: Path, diswet_result):
    output = tmp_path / "result.json"

    written_path = write_result_to_json(
        diswet_result,
        output,
        overwrite=False,
    )

    assert written_path.exists()
    assert written_path == output

    with output.open("r", encoding="utf-8") as f:
        payload = json.load(f)

    assert "hourly_energy" in payload
    assert "impact" in payload
    assert "reduction_ratio" in payload["impact"]


def test_write_result_to_json_overwrite(tmp_path: Path, diswet_result):
    output = tmp_path / "result.json"

    write_result_to_json(diswet_result, output, overwrite=True)
    write_result_to_json(diswet_result, output, overwrite=True)

    assert output.exists()


def test_write_result_to_json_no_overwrite_raises(tmp_path: Path, diswet_result):
    output = tmp_path / "result.json"

    write_result_to_json(diswet_result, output, overwrite=False)

    with pytest.raises(FileExistsError):
        write_result_to_json(diswet_result, output, overwrite=False)


def test_write_result_to_json_creates_parent_dir(tmp_path: Path, diswet_result):
    nested = tmp_path / "a" / "b" / "result.json"

    write_result_to_json(diswet_result, nested, overwrite=False)

    assert nested.exists()
    assert nested.parent.exists()
