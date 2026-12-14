########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Reusable SQL manipulation functionality.
#
########################################################################

"""Public interface for reusable SQL manipulation operations."""

from data_engineering_core.application_logging import instrument

from pathlib import Path
from typing import Any

from data_engineering_core import view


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
) -> dict[str, Any]:
    """Execute configured SQL steps in order."""
    results = dict(datasets or {})

    for definition in configuration["pipeline"].get("manipulate", []):
        path = Path(project_root) / definition["sql"]
        dataframe = sql_file(spark, path)

        if "result" in definition:
            name = definition["result"]
            view.register(dataframe, name)
            results[name] = dataframe

    return results
