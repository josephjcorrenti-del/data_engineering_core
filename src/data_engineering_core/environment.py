########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261203
# Description:         Reusable environment configuration functionality.
#
########################################################################

"""Reusable environment selection functionality."""

from data_engineering_core.application_logging import instrument

from collections.abc import Collection
from pathlib import Path


@instrument()
def resolve_environment(
    environment: str | None,
    available_environments: Collection[str],
) -> str:
    """Resolve an explicitly selected execution environment."""

    if environment is None or not environment.strip():
        raise ValueError("An environment must be explicitly selected.")

    if environment not in available_environments:
        raise ValueError(f"Unknown environment: {environment}")

    return environment


@instrument(parameters=('environment_name',))
def resolve_environment_config(
    environment: str | None,
    config_directory: str | Path,
) -> Path:
    """Resolve the configuration file for a selected environment."""

    directory = Path(config_directory).resolve()

    if not directory.is_dir():
        raise FileNotFoundError(
            f"Environment configuration directory not found: {directory}"
        )

    available_configs = {
        path.stem: path
        for path in directory.glob("*.json")
        if path.is_file()
        and path.resolve().parent == directory
    }

    selected = resolve_environment(
        environment,
        available_configs.keys(),
    )

    return available_configs[selected].resolve()
