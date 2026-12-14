########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Pipeline identification and execution metadata.
#
########################################################################

"""Manage pipeline execution metadata."""

from data_engineering_core.application_logging import instrument

from datetime import UTC, datetime
from importlib.metadata import version
from typing import Any
from uuid import uuid4


@instrument()
def start(
    configuration: dict[str, Any],
    environment: str,
    *,
    correlation_id: str | None = None,
    project_git_commit: str | None = None,
    core_git_commit: str | None = None,
) -> dict[str, Any]:
    """Initialize execution metadata using resolved configuration."""
    execution_id = str(uuid4())

    return {
        "project": configuration["project"]["name"],
        "pipeline": configuration["pipeline"]["name"],
        "environment": environment,
        "execution_id": execution_id,
        "correlation_id": (
            execution_id if correlation_id is None else correlation_id
        ),
        "start_time": datetime.now(UTC).isoformat(),
        "end_time": None,
        "status": "running",
        "core_version": version("data-engineering-core"),
        "project_git_commit": project_git_commit,
        "core_git_commit": core_git_commit,
    }


@instrument()
def success(metadata: dict[str, Any]) -> None:
    """Record successful completion of an execution."""
    metadata["end_time"] = datetime.now(UTC).isoformat()
    metadata["status"] = "success"


@instrument()
def failure(metadata: dict[str, Any]) -> None:
    """Record unsuccessful completion of an execution."""
    metadata["end_time"] = datetime.now(UTC).isoformat()
    metadata["status"] = "failed"
