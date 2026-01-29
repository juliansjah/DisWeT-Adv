from __future__ import annotations

import pandas as pd
from diswet.models import ImpactSummary


def compute_impact(
    hourly_energy: pd.Series,
    intervention_date: pd.Timestamp,
) -> ImpactSummary:
    pre = hourly_energy.loc[hourly_energy.index < intervention_date]
    post = hourly_energy.loc[hourly_energy.index >= intervention_date]

    if pre.empty or post.empty:
        raise ValueError("Insufficient data for impact analysis")

    pre_mean = pre.mean()
    post_mean = post.mean()

    reduction_ratio = (pre_mean - post_mean) / pre_mean

    return ImpactSummary(
        pre_mean=float(pre_mean),
        post_mean=float(post_mean),
        reduction_ratio=float(reduction_ratio),
    )
