from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import numpy as np

@dataclass
class UncertaintyParam:
    name: str
    stage: str
    category: str
    distribution: str
    mean: float
    std: float
    metadata: Dict[str, Any] = field(default_factory=dict)

class CascadedUncertaintyFramework:
    STAGE_MODEL = "Model"
    STAGE_DOWNSCALING = "Downscaling"
    STAGE_ECONOMIC = "Economic"
    
    CATEGORY_ALEATORY = "Aleatory"
    CATEGORY_EPISTEMIC = "Epistemic"
    CATEGORY_SCENARIO = "Scenario"
    
    def __init__(self):
        self.registry: List[UncertaintyParam] = []
        
    def register_uncertainty(
        self,
        name: str,
        stage: str,
        category: str,
        distribution: str,
        mean: float,
        std: float,
        **kwargs
    ):
        param = UncertaintyParam(
            name=name,
            stage=stage,
            category=category,
            distribution=distribution,
            mean=mean,
            std=std,
            metadata=kwargs
        )
        self.registry.append(param)
        
    def get_uncertainties(self) -> List[UncertaintyParam]:
        return self.registry
        
    def get_by_stage(self, stage: str) -> List[UncertaintyParam]:
        return [p for p in self.registry if p.stage == stage]
