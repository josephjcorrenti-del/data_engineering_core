########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Resolve physical data locations.
#
########################################################################

"""Resolve logical locations against environment infrastructure."""

from pathlib import Path

from data_engineering_core.application_logging import instrument


def _within_directory(
    directory: str | Path,
    name: str | Path,
    description: str,
) -> Path:
    """Resolve a local configured path without leaving its owner directory."""
    root = Path(directory).resolve()
    path = (root / name).resolve()

    if not path.is_relative_to(root):
        raise ValueError(
            f"{description} must resolve within its designated directory."
        )

    return path


@instrument()
def file(storage_root: str, location: str) -> str:
    """Resolve a relative storage location against its storage root."""
    return f"{storage_root.rstrip('/')}/{location}"


@instrument()
def table(catalog: str, location: str) -> str:
    """Resolve a logical table location against its catalog."""
    return f"{catalog}.{location}"
