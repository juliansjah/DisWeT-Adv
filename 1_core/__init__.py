"""
DisWeT Core Module

Contains the core deterministic engine, domain models,
and domain-level exceptions.
This module is intentionally free from I/O, CLI, and side effects.
"""

from .diswet_engine import (
    DisWeTEngine,
    DisWeTConfig,
    DisWeTError,
    DataValidationError,
)

from .models import (
    HourlyEnergyResult,
    InterventionImpact,
    DisWeTResult,
)

__all__ = [
    # engine
    "DisWeTEngine",
    "DisWeTConfig",

    # errors
    "DisWeTError",
    "DataValidationError",

    # models
    "HourlyEnergyResult",
    "InterventionImpact",
    "DisWeTResult",
]
