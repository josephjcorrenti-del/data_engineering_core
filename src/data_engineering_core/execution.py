########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Pipeline identification and execution metadata.
#
########################################################################

"""Manage pipeline execution metadata."""

from datetime import UTC, datetime
from importlib.metadata import version
import json
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from uuid import uuid4

from data_engineering_core import application_logging, location
from data_engineering_core.application_logging import instrument


@instrument()
def start(
    configuration: dict[str, Any],
    environment: str,
    *,
    batch_id: str | None = None,
    correlation_id: str | None = None,
    project_git_commit: str | None = None,
    core_git_commit: str | None = None,
) -> dict[str, Any]:
    """Initialize execution metadata using resolved configuration."""
    execution_id = str(uuid4())

    return {
        "project": configuration.get("project", {}).get("name"),
        "pipeline": configuration.get("pipeline", {}).get("name"),
        "environment": environment,
        "execution_id": execution_id,
        "batch_id": str(uuid4()) if batch_id is None else batch_id,
        "correlation_id": correlation_id,
        "operation_id": None,
        "operations": operation_manifest(configuration),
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


def execution_path(
    config: dict[str, Any],
    metadata: dict[str, Any],
) -> Path:
    """Resolve persistent execution metadata storage."""
    environment = config["environment"]

    root = location.file(
        environment["storage_root"],
        environment["operations"]["executions"],
    )

    day = datetime.fromisoformat(
        metadata["start_time"]
    ).astimezone(UTC).strftime("%Y%m%d")

    return Path(root) / day / f'{metadata["execution_id"]}.json'


@instrument()
def persist(
    config: dict[str, Any],
    metadata: dict[str, Any],
) -> Path:
    """Persist completed execution metadata."""
    if metadata["status"] not in ("success", "failed"):
        raise ValueError("Execution must be completed before persistence.")

    payload = json.dumps(
        {
            "schema_version": 1,
            **metadata,
        },
        indent=4,
        ensure_ascii=False,
        allow_nan=False,
    )

    path = execution_path(config, metadata)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("x", encoding="utf-8") as output:
        output.write(payload + "\n")

    return path


def operation_manifest(
    configuration: dict[str, Any],
) -> list[dict[str, Any]]:
    """Identify configured operations in execution order."""
    pipeline = configuration.get("pipeline", {})
    operations = []

    groups = (
        ("read", pipeline.get("in", {}).keys()),
        (
            "manipulate",
            (
                step.get("result", step["sql"])
                for step in pipeline.get("manipulate", [])
            ),
        ),
        ("write", pipeline.get("out", {}).keys()),
    )

    for operation, names in groups:
        for name in names:
            operations.append({
                "operation_id": str(uuid4()),
                "sequence": len(operations) + 1,
                "operation": operation,
                "name": name,
                "status": "unexecuted",
            })

    return operations


@contextmanager
def operation(
    metadata: dict[str, Any] | None,
    operation_type: str,
    index: int,
):
    """Track one configured processing operation."""
    if metadata is None or "operations" not in metadata:
        yield
        return

    operations = [
        item for item in metadata["operations"]
        if item["operation"] == operation_type
    ]

    current = operations[index]
    previous = metadata.get("operation_id")
    metadata["operation_id"] = current["operation_id"]

    try:
        with application_logging.operation_context(
            current["operation_id"]
        ):
            try:
                yield
            except Exception:
                current["status"] = "failed"
                raise
            else:
                current["status"] = "success"
    finally:
        metadata["operation_id"] = previous
