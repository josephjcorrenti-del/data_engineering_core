########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261208
# Description:         Reusable configuration functionality.
#
########################################################################

"""Configuration loading functionality."""

from pathlib import Path
from typing import Any

from data_engineering_core import read


def load(path: str | Path) -> dict[str, Any]:
    """Load a JSON configuration file."""

    return read.json_as_dict(path)
