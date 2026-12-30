########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261217
# Description:         Reusable source provenance functionality.
#
########################################################################

"""Create and persist source provenance metadata."""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from data_engineering_core import location
from data_engineering_core.application_logging import instrument


def utc_timestamp() -> str:
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


@instrument()
def checksum(
    path: str | Path,
    algorithm: str = "sha256",
) -> dict[str, str]:
    """Calculate a checksum from actual file contents."""
    digest = hashlib.new(algorithm)

    if digest.digest_size == 0:
        raise ValueError(
            "Checksum algorithm must have a fixed digest length."
        )

    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)

    return {
        "algorithm": digest.name,
        "value": digest.hexdigest(),
    }


@instrument()
def create_record(
    *,
    source_name: str,
    source_location: str | None = None,
    source_version: str | None = None,
    original_filename: str | None = None,
    source_references: list[str] | None = None,
    acquisition_timestamp: str | datetime | None = None,
    acquisition_method: str | None = None,
    file_path: str | Path | None = None,
    checksum_algorithm: str = "sha256",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Construct a versioned source provenance record."""
    if not isinstance(source_name, str) or not source_name.strip():
        raise ValueError("Source name must be a nonempty string.")

    optional_strings = {
        "source_location": source_location,
        "source_version": source_version,
        "original_filename": original_filename,
        "acquisition_method": acquisition_method,
    }

    for name, value in optional_strings.items():
        if value is not None and (
            not isinstance(value, str) or not value.strip()
        ):
            raise ValueError(f"{name} must be a nonempty string.")

    if source_references is not None and (
        not isinstance(source_references, list)
        or any(
            not isinstance(reference, str) or not reference.strip()
            for reference in source_references
        )
    ):
        raise ValueError(
            "Source references must be a list of nonempty strings."
        )

    if acquisition_timestamp is not None:
        acquired = (
            datetime.fromisoformat(acquisition_timestamp)
            if isinstance(acquisition_timestamp, str)
            else acquisition_timestamp
        )

        if not isinstance(acquired, datetime):
            raise ValueError(
                "Acquisition timestamp must be a datetime or ISO string."
            )

        if acquired.utcoffset() is None:
            raise ValueError(
                "Acquisition timestamp must include a timezone."
            )

        acquisition_timestamp = acquired.astimezone(
            timezone.utc
        ).isoformat()

    metadata = metadata or {}

    return {
        "schema_version": 1,
        "provenance_id": str(uuid4()),
        "creation_timestamp": utc_timestamp(),
        "source": {
            "name": source_name,
            "location": source_location,
            "version": source_version,
            "original_filename": original_filename,
            "references": (
                list(source_references)
                if source_references is not None
                else None
            ),
        },
        "acquisition": {
            "timestamp": acquisition_timestamp,
            "method": acquisition_method,
        },
        "file": {
            "location": str(file_path) if file_path is not None else None,
            "checksum": (
                checksum(file_path, checksum_algorithm)
                if file_path is not None
                else None
            ),
        },
        "execution": {
            name: metadata.get(name)
            for name in (
                "project",
                "environment",
                "pipeline",
                "batch_id",
                "correlation_id",
                "execution_id",
                "operation_id",
            )
        },
    }


def provenance_path(
    configuration: dict[str, Any],
    record: dict[str, Any],
) -> Path:
    """Resolve persistent provenance storage."""
    environment = configuration["environment"]

    root = location.file(
        environment["storage_root"],
        environment["operations"]["provenance"],
    )

    day = datetime.fromisoformat(
        record["creation_timestamp"]
    ).astimezone(timezone.utc).strftime("%Y%m%d")

    return Path(root) / day / f'{record["provenance_id"]}.json'


@instrument()
def persist(
    configuration: dict[str, Any],
    record: dict[str, Any],
) -> Path:
    """Persist provenance without replacing an existing record."""
    path = provenance_path(configuration, record)

    payload = json.dumps(
        record,
        indent=4,
        ensure_ascii=False,
        allow_nan=False,
    )

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("x", encoding="utf-8") as output:
        output.write(payload + "\n")

    return path


@instrument()
def record(
    configuration: dict[str, Any] | None = None,
    *,
    persistent: bool = False,
    **parameters: Any,
) -> dict[str, Any]:
    """Create and optionally persist source provenance."""
    if persistent and configuration is None:
        raise ValueError(
            "Configuration is required for persistent provenance."
        )

    result = create_record(**parameters)

    if persistent:
        persist(configuration, result)

    return result
