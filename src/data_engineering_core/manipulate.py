########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Reusable SQL manipulation functionality.
#
########################################################################

"""Public interface for reusable SQL manipulation operations."""

from data_engineering_core import execution
from data_engineering_core.application_logging import instrument

from pathlib import Path
from typing import Any

from data_engineering_core import audit, location, view


@instrument()
def sql(
    spark: Any,
    statement: str,
    **parameters: Any,
) -> Any:
    """Execute a native Spark SQL statement."""
    return spark.sql(statement, **parameters)


@instrument(parameters=("path", "encoding"))
def sql_file(
    spark: Any,
    path: str | Path,
    encoding: str = "utf-8",
    **parameters: Any,
) -> Any:
    """Load and execute a standalone SQL file."""
    statement = Path(path).read_text(encoding=encoding)
    return sql(spark, statement, **parameters)


@instrument()
def steps(
    spark: Any,
    configuration: dict[str, Any],
    project_root: str | Path,
    datasets: dict[str, Any] | None = None,
    *,
    metadata: dict[str, Any] | None = None,
    audit_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Execute configured SQL steps in order."""
    view.validate_session(spark)
    results = dict(datasets or {})

    for index, definition in enumerate(
        configuration["pipeline"].get("manipulate", [])
    ):
        with execution.operation(metadata, "manipulate", index):
            path = location._within_directory(
                project_root, definition["sql"], "SQL file"
            )
            dataframe = sql_file(spark, path)

            if "result" in definition:
                name = definition["result"]
                settings = definition.get("audit", {})

                if metadata is not None and settings.get("enabled"):
                    metrics = audit.aggregate(dataframe, settings)

                    record = audit.record(
                        configuration,
                        metadata,
                        settings,
                        "manipulate",
                        name,
                        str(path),
                        metrics,
                    )

                    if audit_records is not None:
                        audit_records.append(record)

                view.register(dataframe, name)
                results[name] = dataframe

    return results
