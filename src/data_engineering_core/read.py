########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261208
# Description:         Reusable data reading functionality.
#
########################################################################

"""Public interface for reusable read operations."""

from data_engineering_core import execution
from data_engineering_core.application_logging import instrument

import json as _json
from pathlib import Path
from typing import Any

from data_engineering_core import audit, location, view


@instrument(
    parameters=(
        "path",
        "format",
        "options.header",
        "options.delimiter",
        "options.inferSchema",
        "options.encoding",
        "options.mode",
    )
)
def file(
    spark: Any,
    path: str,
    format: str,
    *,
    options: dict[str, Any] | None = None,
    **parameters: Any,
) -> Any:
    """Read a file using a native Spark data format."""
    return spark.read.options(**(options or {})).load(
        path=path,
        format=format,
        **parameters,
    )


@instrument()
def csv(spark: Any, path: str, **parameters: Any) -> Any:
    """Read CSV data as a Spark DataFrame."""
    return file(spark, path, "csv", **parameters)


@instrument()
def json(spark: Any, path: str, **parameters: Any) -> Any:
    """Read JSON data as a Spark DataFrame."""
    return file(spark, path, "json", **parameters)


@instrument()
def parquet(spark: Any, path: str, **parameters: Any) -> Any:
    """Read Parquet data as a Spark DataFrame."""
    return file(spark, path, "parquet", **parameters)


@instrument()
def delta(spark: Any, path: str, **parameters: Any) -> Any:
    """Read Delta data as a Spark DataFrame."""
    return file(spark, path, "delta", **parameters)


@instrument(parameters=("name",))
def table(
    spark: Any,
    name: str,
    *,
    options: dict[str, Any] | None = None,
    **parameters: Any,
) -> Any:
    """Read a catalog table as a Spark DataFrame."""
    return spark.read.options(
        **{**(options or {}), **parameters}
    ).table(name)


@instrument()
def inputs(
    spark: Any,
    configuration: dict[str, Any],
    *,
    metadata: dict[str, Any] | None = None,
    audit_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Read configured inputs and register named temporary views."""
    view.validate_session(spark)
    environment = configuration["environment"]
    datasets = {}

    for index, (name, definition) in enumerate(
        configuration["pipeline"].get("in", {}).items()
    ):
        with execution.operation(metadata, "read", index):
            parameters = {
                key: value
                for key, value in definition.items()
                if key not in ("type", "location", "audit")
            }

            if definition["type"] == "file":
                path = location.file(
                    environment["storage_root"],
                    definition["location"],
                )
                dataframe = file(spark, path, **parameters)

            else:
                table_name = location.table(
                    environment["catalog"],
                    definition["location"],
                )
                dataframe = table(spark, table_name, **parameters)

            settings = definition.get("audit", {})

            if metadata is not None and settings.get("enabled"):
                metrics = audit.aggregate(dataframe, settings)

                record = audit.record(
                    configuration,
                    metadata,
                    settings,
                    "read",
                    name,
                    path if definition["type"] == "file" else table_name,
                    metrics,
                )

                if audit_records is not None:
                    audit_records.append(record)

            view.register(dataframe, name)
            datasets[name] = dataframe

    return datasets


@instrument(parameters=("path", "encoding"))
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
