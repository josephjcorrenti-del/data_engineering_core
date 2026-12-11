########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261208
# Description:         Reusable data reading functionality.
#
########################################################################

"""Public interface for reusable read operations."""

import json as _json
from pathlib import Path
from typing import Any

from data_engineering_core import location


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


def csv(spark: Any, path: str, **parameters: Any) -> Any:
    """Read CSV data as a Spark DataFrame."""
    return file(spark, path, "csv", **parameters)


def json(spark: Any, path: str, **parameters: Any) -> Any:
    """Read JSON data as a Spark DataFrame."""
    return file(spark, path, "json", **parameters)


def parquet(spark: Any, path: str, **parameters: Any) -> Any:
    """Read Parquet data as a Spark DataFrame."""
    return file(spark, path, "parquet", **parameters)


def delta(spark: Any, path: str, **parameters: Any) -> Any:
    """Read Delta data as a Spark DataFrame."""
    return file(spark, path, "delta", **parameters)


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


def inputs(
    spark: Any,
    configuration: dict[str, Any],
) -> dict[str, Any]:
    """Read configured inputs and register named temporary views."""
    environment = configuration["environment"]
    datasets = {}

    for name, definition in configuration["pipeline"].get("in", {}).items():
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

        dataframe.createOrReplaceTempView(name)
        datasets[name] = dataframe

    return datasets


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
