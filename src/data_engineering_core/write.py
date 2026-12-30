########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Reusable data persistence functionality.
#
########################################################################

"""Public interface for reusable write operations."""

from data_engineering_core import execution
from data_engineering_core.application_logging import instrument

import json as jsonlib
from typing import Any

from uuid import uuid4

from data_engineering_core import audit, location, read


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
    *,
    metadata: dict[str, Any] | None = None,
    audit_records: list[dict[str, Any]] | None = None,
) -> None:
    """Persist configured named datasets."""
    environment = configuration["environment"]
    named_datasets = {
        name.casefold(): dataframe
        for name, dataframe in datasets.items()
    }

    for index, (name, definition) in enumerate(
        configuration["pipeline"].get("out", {}).items()
    ):
        with execution.operation(metadata, "write", index):
            dataframe = named_datasets[definition["source"].casefold()]

            parameters = {
                key: value
                for key, value in definition.items()
                if key not in ("source", "type", "location", "audit")
            }

            is_table = definition["type"] == "table"

            if is_table:
                destination = location.table(
                    environment["catalog"],
                    definition["location"],
                )
                writer = table
            else:
                destination = location.file(
                    environment["storage_root"],
                    definition["location"],
                )
                writer = file

            settings = definition.get("audit", {})
            enabled = metadata is not None and settings.get("enabled")

            if not enabled:
                writer(dataframe, destination, **parameters)
                continue

            write_id = str(uuid4())
            is_delta = parameters.get("format", "delta").casefold() == "delta"
            mode = parameters.get("mode", "overwrite").casefold()

            if is_delta:
                options = dict(parameters.get("options", {}))

                user_metadata = None

                for mapping in (options, parameters):
                    for key in list(mapping):
                        if key.casefold() == "usermetadata":
                            user_metadata = mapping.pop(key)

                options["userMetadata"] = jsonlib.dumps({
                    "audit_write_id": write_id,
                    "user_metadata": user_metadata,
                })

                parameters["options"] = options

            if mode == "ignore":
                metrics = audit.aggregate(dataframe, settings)
                writer(dataframe, destination, **parameters)
            else:
                observed, observation = audit.observe(
                    dataframe,
                    settings,
                )

                if observation is None:
                    metrics = audit.aggregate(dataframe, settings)
                    writer(dataframe, destination, **parameters)
                else:
                    writer(observed, destination, **parameters)

                    metrics = audit.observed_metrics(
                        observation,
                        dataframe,
                        settings,
                    )

            spark = dataframe.sparkSession

            if is_delta:
                metrics.update(
                    audit.delta_metrics(
                        spark,
                        destination,
                        write_id,
                        is_table=is_table,
                    )
                )

            if settings.get("verify_destination"):
                if is_table:
                    persisted = read.table(spark, destination)
                else:
                    persisted = read.file(
                        spark,
                        destination,
                        parameters["format"],
                        options=definition.get("options", {}),
                    )

                metrics.update(
                    audit.destination_metrics(persisted, settings)
                )

            record = audit.record(
                configuration,
                metadata,
                settings,
                "write",
                name,
                destination,
                metrics,
                write_id=write_id,
            )

            if audit_records is not None:
                audit_records.append(record)
