########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Reusable data persistence functionality.
#
########################################################################

"""Public interface for reusable write operations."""

from data_engineering_core.application_logging import instrument

from typing import Any

from data_engineering_core import location


@instrument(parameters=("path", "format", "mode"))
def file(
    dataframe: Any,
    path: str,
    format: str,
    mode: str = "overwrite",
    *,
    options: dict[str, Any] | None = None,
    **parameters: Any,
) -> None:
    """Write a DataFrame using a native Spark file format."""
    dataframe.write.options(**(options or {})).save(
        path=path,
        format=format,
        mode=mode,
        **parameters,
    )


@instrument()
def csv(dataframe: Any, path: str, **parameters: Any) -> None:
    """Write a DataFrame as CSV."""
    file(dataframe, path, "csv", **parameters)


@instrument()
def json(dataframe: Any, path: str, **parameters: Any) -> None:
    """Write a DataFrame as JSON."""
    file(dataframe, path, "json", **parameters)


@instrument()
def parquet(dataframe: Any, path: str, **parameters: Any) -> None:
    """Write a DataFrame as Parquet."""
    file(dataframe, path, "parquet", **parameters)


@instrument()
def delta(dataframe: Any, path: str, **parameters: Any) -> None:
    """Write a DataFrame as Delta."""
    file(dataframe, path, "delta", **parameters)


@instrument(parameters=("name", "format", "mode"))
def table(
    dataframe: Any,
    name: str,
    format: str = "delta",
    mode: str = "overwrite",
    *,
    options: dict[str, Any] | None = None,
    **parameters: Any,
) -> None:
    """Write a DataFrame to a catalog table."""
    dataframe.write.options(**(options or {})).saveAsTable(
        name=name,
        format=format,
        mode=mode,
        **parameters,
    )


@instrument()
def outputs(
    datasets: dict[str, Any],
    configuration: dict[str, Any],
) -> None:
    """Persist configured named datasets."""
    environment = configuration["environment"]
    named_datasets = {
        name.casefold(): dataframe
        for name, dataframe in datasets.items()
    }

    for definition in configuration["pipeline"].get("out", {}).values():
        dataframe = named_datasets[definition["source"].casefold()]

        parameters = {
            key: value
            for key, value in definition.items()
            if key not in ("source", "type", "location", "audit")
        }

        if definition["type"] == "file":
            path = location.file(
                environment["storage_root"],
                definition["location"],
            )
            file(dataframe, path, **parameters)

        else:
            table_name = location.table(
                environment["catalog"],
                definition["location"],
            )
            table(dataframe, table_name, **parameters)
