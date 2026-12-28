########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261216
# Description:         Reusable operational audit functionality.
#
########################################################################

"""Collect and persist operational audit metrics."""

import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

from data_engineering_core import location
from data_engineering_core.application_logging import instrument


RESERVED_METRICS = frozenset({
    "record_count",
    "committed_record_count",
    "destination_record_count",
    "delta_version",
    "output_bytes",
    "files_written",
    "files_removed",
    "bytes_removed",
})


def expressions(settings: dict[str, Any]) -> dict[str, str]:
    """Return default and configured aggregation expressions."""
    configured = settings.get("metrics", {})

    conflicts = {
        name
        for name in configured
        if (
            name.casefold() in RESERVED_METRICS
            or name.casefold().startswith("destination_")
        )
    }

    if conflicts:
        raise ValueError(
            f"Reserved audit metric names: {sorted(conflicts)}"
        )

    if len({name.casefold() for name in configured}) != len(configured):
        raise ValueError("Duplicate audit metric names.")

    return {
        "record_count": "COUNT(*)",
        **configured,
    }


def metric(
    value: Any,
    method: str,
    *,
    available: bool = True,
) -> dict[str, Any]:
    """Represent a metric without confusing null and unavailable."""
    return {
        "value": value if available else None,
        "method": method,
        "status": "available" if available else "unavailable",
    }


@instrument()
def aggregate(
    dataframe: Any,
    settings: dict[str, Any],
) -> dict[str, Any]:
    """Collect all requested metrics in one aggregation action."""
    from pyspark.sql import functions as F

    requested = expressions(settings)

    result = dataframe.agg(
        *[
            F.expr(expression).alias(name)
            for name, expression in requested.items()
        ]
    ).collect()[0].asDict()

    return {
        name: metric(result[name], "aggregation")
        for name in requested
    }


@instrument()
def observe(
    dataframe: Any,
    settings: dict[str, Any],
) -> tuple[Any, Any]:
    """Attach a fresh observation to an audited write."""
    from pyspark.errors import AnalysisException
    from pyspark.sql import Observation
    from pyspark.sql import functions as F

    observation = Observation(str(uuid4()))

    try:
        observed = dataframe.observe(
            observation,
            *[
                F.expr(expression).alias(name)
                for name, expression in expressions(settings).items()
            ],
        )

        # Resolve the observed plan before executing the write.
        _ = observed.schema

    except AnalysisException as error:
        if not (error.getCondition() or "").startswith(
            "INVALID_OBSERVED_METRICS"
        ):
            raise

        return dataframe, None

    return observed, observation


@instrument()
def observed_metrics(
    observation: Any,
    dataframe: Any,
    settings: dict[str, Any],
) -> dict[str, Any]:
    """Retrieve observation metrics or explicitly aggregate."""
    if observation is None:
        return aggregate(dataframe, settings)

    values = observation.get
    requested = expressions(settings)

    if not all(name in values for name in requested):
        return aggregate(dataframe, settings)

    return {
        name: metric(values[name], "observation")
        for name in requested
    }


@instrument()
def delta_metrics(
    spark: Any,
    destination: str,
    write_id: str,
    *,
    is_table: bool,
) -> dict[str, Any]:
    """Retrieve metrics for a specifically identified Delta commit."""
    from pyspark.sql import functions as F

    if is_table:
        identifier = ".".join(
            f"`{part.replace('`', '``')}`"
            for part in destination.split(".")
        )
    else:
        escaped = destination.replace("`", "``")
        identifier = f"delta.`{escaped}`"

    history = spark.sql(
        f"DESCRIBE HISTORY {identifier}"
    )

    commits = (
        history
        .where(
            F.get_json_object(
                F.col("userMetadata"),
                "$.audit_write_id",
            ) == write_id
        )
        .select("version", "operationMetrics")
        .limit(2)
        .collect()
    )

    if len(commits) > 1:
        raise ValueError(
            "Multiple Delta commits match the audit write identifier."
        )

    commit = commits[0].asDict() if commits else {}
    values = commit.get("operationMetrics") or {}

    mapping = {
        "committed_record_count": "numOutputRows",
        "output_bytes": "numOutputBytes",
        "files_written": "numFiles",
        "files_removed": "numRemovedFiles",
        "bytes_removed": "numRemovedBytes",
    }

    result = {
        name: metric(
            int(values[key]) if values.get(key) is not None else None,
            "delta_history",
            available=values.get(key) is not None,
        )
        for name, key in mapping.items()
    }

    result["delta_version"] = metric(
        commit.get("version"),
        "delta_history",
        available=commit.get("version") is not None,
    )

    return result


@instrument()
def destination_metrics(
    dataframe: Any,
    settings: dict[str, Any],
) -> dict[str, Any]:
    """Collect independent destination verification metrics."""
    collected = aggregate(dataframe, settings)

    return {
        f"destination_{name}": {
            **value,
            "method": "destination_aggregation",
        }
        for name, value in collected.items()
    }


def create_record(
    metadata: dict[str, Any],
    operation: str,
    dataset: str | None,
    physical_location: str | None,
    metrics: dict[str, Any],
    *,
    write_id: str | None = None,
) -> dict[str, Any]:
    """Create a versioned operational audit record."""
    record = {
        "schema_version": 1,
        "audit_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "execution": {
            name: metadata[name]
            for name in (
                "project",
                "pipeline",
                "environment",
                "batch_id",
                "correlation_id",
                "execution_id",
                "operation_id",
            )
            if name in metadata
        },
        "operation": operation,
        "dataset": dataset,
        "location": physical_location,
        "metrics": metrics,
    }

    if write_id is not None:
        record["write_id"] = write_id

    return record


def audit_path(
    configuration: dict[str, Any],
    record: dict[str, Any],
) -> Path:
    """Resolve persistent audit storage."""
    environment = configuration["environment"]

    root = location.file(
        environment["storage_root"],
        environment["operations"]["audits"],
    )

    day = datetime.fromisoformat(
        record["timestamp"]
    ).astimezone(timezone.utc).strftime("%Y%m%d")

    return Path(root) / day / f'{record["audit_id"]}.json'


def _json_value(value: Any) -> Any:
    """Serialize supported values without losing decimal precision."""
    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    raise TypeError(
        f"Unsupported audit value type: {type(value).__name__}"
    )


@instrument()
def persist(
    configuration: dict[str, Any],
    record: dict[str, Any],
) -> Path:
    """Persist one audit record without replacing existing records."""
    path = audit_path(configuration, record)

    payload = json.dumps(
        record,
        indent=4,
        ensure_ascii=False,
        allow_nan=False,
        default=_json_value,
    )

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("x", encoding="utf-8") as output:
        output.write(payload + "\n")

    return path


@instrument()
def record(
    configuration: dict[str, Any],
    metadata: dict[str, Any],
    settings: dict[str, Any],
    operation: str,
    dataset: str | None,
    physical_location: str | None,
    metrics: dict[str, Any],
    *,
    write_id: str | None = None,
) -> dict[str, Any]:
    """Create and optionally persist an operational audit record."""
    result = create_record(
        metadata,
        operation,
        dataset,
        physical_location,
        metrics,
        write_id=write_id,
    )

    if settings.get("persistent", False):
        persist(configuration, result)

    return result
