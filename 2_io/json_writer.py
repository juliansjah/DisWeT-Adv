"""
JSON writer for DisWeT results.

Responsible only for persistence (I/O), not domain logic.
"""

from __future__ import annotations

from pathlib import Path
from typing import Union
import json

from diswet.core.models import DisWeTResult


__all__ = ["write_result_to_json"]


def write_result_to_json(
    result: DisWeTResult,
    output_path: Union[str, Path],
    *,
    indent: int = 2,
    overwrite: bool = False,
) -> Path:
    """
    Write DisWeTResult to a JSON file.

    Parameters
    ----------
    result : DisWeTResult
        Validated DisWeT result object.
    output_path : str | Path
        Target JSON file path.
    indent : int, optional
        JSON indentation level.
    overwrite : bool, optional
        Whether to overwrite existing file.

    Returns
    -------
    Path
        Path to written JSON file.
    """

    path = Path(output_path)

    if path.exists() and not overwrite:
        raise FileExistsError(
            f"File already exists: {path}. "
            "Use overwrite=True to replace it."
        )

    path.parent.mkdir(parents=True, exist_ok=True)

    payload = result.to_dict()

    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=indent)

    return path
