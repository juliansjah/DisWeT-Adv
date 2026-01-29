"""
DisWeT I/O Module.

Contains persistence utilities (writers/readers).
This module must not contain domain logic.
"""

from .json_writer import write_result_to_json

__all__ = [
    "write_result_to_json",
]
