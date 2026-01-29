from __future__ import annotations

import numpy as np
import pandas as pd
from typing import Tuple


def monte_carlo_hourly_energy(
    base_hourly: pd.Series,
    n_iter: int,
    sigma: float = 0.1,
) -> Tuple[pd.Series, pd.Series]:
    """
    Returns mean and std Series.
    """
    values = base_hourly.values
    samples = np.random.normal(
        loc=values,
        scale=sigma * values,
        size=(n_iter, len(values)),
    )

    mean = samples.mean(axis=0)
    std = samples.std(axis=0)

    return (
        pd.Series(mean, index=base_hourly.index),
        pd.Series(std, index=base_hourly.index),
    )
