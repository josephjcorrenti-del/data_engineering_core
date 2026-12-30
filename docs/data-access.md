# Data Access

## Purpose

Provide reusable data access through native Spark interfaces
without imposing project-specific processing requirements.

## Public Interface

| Function | Responsibility |
| --- | --- |
| read.file | Read any native Spark file format |
| read.csv | Read CSV data |
| read.json | Read JSON data |
| read.parquet | Read Parquet data |
| read.delta | Read Delta data |
| read.table | Read a catalog table |
| read.inputs | Process configured input datasets |
| read.json_as_dict | Read a local JSON object |

Spark readers return DataFrames.

Format-specific readers delegate to the general file reader.

## Native Spark Integration

The Spark session is supplied by the caller.

Native reader options and parameters are passed through
to Spark. The core does not maintain an exhaustive
registry of supported formats or options.

Native Spark exceptions propagate to the caller.

## Location Resolution

Configured file locations are resolved against the
environment storage root.

Configured table locations are resolved against the
environment catalog.

Shared location resolution is provided by location.py.

Direct reader calls accept physical locations.

## Examples

```python
from data_engineering_core import read

df = read.csv(
    spark,
    "/Volumes/sandbox/bronze/source_files/example.csv",
    options={"header": True, "inferSchema": False},
)
typed = read.csv(
    spark,
    "/Volumes/sandbox/bronze/source_files/example.csv",
    schema="id INT, name STRING, amount INT",
    options={"header": True},
)
table = read.table(spark, "sandbox.silver.example_measurements")
```

Direct reads return Spark DataFrames; use native actions to inspect them.
Native exceptions may be deferred until an action. Direct readers do
not automatically create execution or audit records.

See [Python API Reference](python-api.md).

## Configured Inputs

read.inputs consumes resolved pipeline configuration.

Each configured input is read and registered as a
temporary Spark view using its logical dataset name.

The function returns a dictionary of named DataFrames.

Omitted or empty input definitions return an empty
dictionary.

## Operational Integration

Configured reads participate in application logging, operational
auditing and pipeline failure handling. With auditing enabled,
record counts and configured aggregates are collected, and persistence
is optional. Pipeline processing associates the read with its runtime
operation identifier. Bronze CSV and Silver catalog reads were verified
in Databricks on 28-Dec-2026.

## Remaining Integration

Managed temporary view scope behavior was verified in local Spark
and Databricks on 29-Dec-2026.

Independent CSV parameter/option and catalog read verification passed
in Databricks on 28-Dec-2026. See [Databricks Usage](databricks.md).
Broader native parameter coverage remains incremental.

Expanded native Spark method support and explicit
cross-environment access are tracked in the backlog.

## Governing Decisions

- Decision 012 - SQL-First Data Processing.
- Decision 014 - Environment Configuration.
- Decision 015 - Native Spark Integration.
- Decision 018 - Pipeline Configuration Contract.

## Shared Temporary View Registration

Configured input datasets are registered through
view.register.

This interface is shared with SQL manipulation.

Direct reader functions return DataFrames without
automatically registering temporary views.

Use `with view.scope(spark):` around configured processing and any
subsequent DataFrame actions to manage view cleanup. Direct readers
return DataFrames without registering views. Configured read inputs
register names through the current scope; unscoped registration remains
caller-managed. See [Pipeline Execution](pipeline-execution.md).
