from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

@dataclass
class UncertaintyParam:
    name: str
    stage: str
    category: str
    distribution: str
    mean: float
    std: float
    metadata: dict[str, Any] = field(default_factory=dict)

class CascadedUncertaintyFramework:
    STAGE_MODEL = "model"
    STAGE_ECONOMIC = "economic"
    CATEGORY_ALEATORY = "aleatory"
    CATEGORY_EPISTEMIC = "epistemic"
    CATEGORY_SCENARIO = "scenario"

    def __init__(self):
        self.registry: list[UncertaintyParam] = []
        
    def register_uncertainty(
        self,
        name: str,
        stage: str,
        category: str,
        distribution: str,
        mean: float,
        std: float,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        if std < 0:
            raise ValueError(f"Standard deviation cannot be negative for parameter '{name}'")
            
        valid_distributions = {"normal", "lognormal", "uniform", "triangular"}
        if distribution not in valid_distributions:
            # Just a warning or strict? Let's be strict for robustness
            raise ValueError(f"Unsupported distribution '{distribution}'. Must be one of {valid_distributions}")

        param = UncertaintyParam(
            name=name,
            stage=stage,
            category=category,
            distribution=distribution,
            mean=mean,
            std=std,
            metadata=metadata or {},
        )
        self.registry.append(param)
        
    def get_uncertainties(self) -> list[UncertaintyParam]:
        return self.registry
