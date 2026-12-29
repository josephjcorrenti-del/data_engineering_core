########################################################################
#
# Author:               jcorrenti
# Initialization Date:  20261215
# Description:          Structured execution error reporting.
#
########################################################################

"""Create and persist structured execution error records."""

import json
import logging
import sys

from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from data_engineering_core import location
from data_engineering_core.application_logging import (
    exception_details,
    instrument,
)


logger = logging.getLogger(__name__)


@instrument()
def failed_operation(error: BaseException) -> str | None:
    """Identify the deepest core operation in an exception traceback."""
    current = error.__traceback__
    operation = None

    while current is not None:
        frame = current.tb_frame
        module = frame.f_globals.get("__name__", "")
        function = frame.f_code.co_name

        if (
            module.startswith("data_engineering_core.")
            and module != "data_engineering_core.application_logging"
        ):
            operation = (
                module.removeprefix("data_engineering_core.")
                + "."
                + function
            )

        current = current.tb_next

    return operation


@instrument()
def create(
    metadata: dict[str, Any],
    *,
    error: BaseException | None = None,
    operation: str | None = None,
    classification: str = "technical",
    message: str | None = None,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a structured error record."""
    if operation is None and error is not None:
        operation = failed_operation(error)

    if message is None:
        message = (
            f"{type(error).__name__} during processing"
            if error is not None
            else "Processing failure"
        )

    return {
        "schema_version": 1,
        "error_id": str(uuid4()),
        "timestamp": datetime.now(UTC).isoformat(),
        "classification": classification,
        "operation": operation,
        "message": message,
        "execution": {
            **{
                name: value
                for name, value in metadata.items()
                if name != "operations"
            },
            "operation_id": next(
                (
                    item["operation_id"]
                    for item in metadata.get("operations", [])
                    if item["status"] == "failed"
                ),
                metadata.get("operation_id"),
            ),
        },
        "exception": (
            exception_details(error)
            if error is not None
            else None
        ),
        "details": dict(details or {}),
    }


@instrument()
def error_path(
    config: dict[str, Any],
    record: dict[str, Any],
) -> Path:
    """Resolve the configured error record destination."""
    environment = config["environment"]

    directory = location.file(
        environment["storage_root"],
        environment["operations"]["errors"],
    )

    date = datetime.fromisoformat(
        record["timestamp"]
    ).astimezone(UTC).strftime("%Y%m%d")

    execution_id = record["execution"]["execution_id"]
    # An initialization failure has no established execution identifier.
    if execution_id is None:
        execution_id = "uninitialized"
    error_id = record["error_id"]

    return (
        Path(directory)
        / date
        / f"{execution_id}_{error_id}.json"
    )


@instrument()
def persist(
    config: dict[str, Any],
    record: dict[str, Any],
) -> Path:
    """Persist a structured error record as JSON."""
    contents = json.dumps(
        record,
        ensure_ascii=False,
        allow_nan=False,
        indent=4,
    )

    path = error_path(config, record)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("x", encoding="utf-8") as file:
        file.write(contents + "\n")

    return path


@instrument()
def report(
    config: dict[str, Any],
    metadata: dict[str, Any],
    *,
    error: BaseException | None = None,
    operation: str | None = None,
    classification: str = "technical",
    message: str | None = None,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create and optionally persist a structured error record."""
    record = create(
        metadata,
        error=error,
        operation=operation,
        classification=classification,
        message=message,
        details=details,
    )

    operations = config.get(
        "environment", {}
    ).get("operations", {})

    if operations.get("errors"):
        persist(config, record)

    return record


def report_failure(
    config: dict[str, Any],
    metadata: dict[str, Any],
    error: BaseException,
) -> None:
    """Report an execution failure without replacing its exception."""
    try:
        report(config, metadata, error=error)

    except Exception:
        try:
            logger.error(
                "Structured error reporting failed",
                exc_info=True,
            )
        except Exception:
            try:
                print(
                    "Structured error reporting failed",
                    file=sys.stderr,
                )
            except Exception:
                pass
