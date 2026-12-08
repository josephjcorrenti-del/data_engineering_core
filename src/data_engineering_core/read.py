########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261208
# Description:         Reusable data reading functionality.
#
########################################################################

"""Public interface for reusable read operations."""

import json as _json
from pathlib import Path
from typing import Any


def json_as_dict(
    path: str | Path,
    encoding: str = "utf-8",
) -> dict[str, Any]:
    """Read a JSON file containing a top-level object."""

    with Path(path).open("r", encoding=encoding) as file:
        result = _json.load(file)

    if not isinstance(result, dict):
        raise ValueError(f"Expected a JSON object: {path}")

    return result
