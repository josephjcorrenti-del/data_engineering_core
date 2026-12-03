"""Reusable environment selection functionality."""

from collections.abc import Collection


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
