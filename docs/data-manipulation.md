# Data Manipulation

## Purpose

Provide reusable SQL manipulation capabilities using
Spark DataFrames without requiring intermediate persistence.

## Public Interface

| Function | Responsibility |
| --- | --- |
| manipulate.sql | Execute native Spark SQL |
| manipulate.sql_file | Load and execute a SQL file |
| manipulate.steps | Execute configured SQL steps in order |
| view.register | Register a DataFrame as a temporary view |

## SQL Execution

SQL statements are passed directly to Spark.

Direct SQL execution supports native Spark parameters.

SQL files use UTF-8 encoding by default.

Configured SQL file locations are resolved relative to
the project repository.

Native exceptions propagate to the caller.

## Examples

```python
from data_engineering_core import manipulate, read, view

df = read.table(spark, "sandbox.silver.example_measurements")
view.register(df, "measurements")
result = manipulate.sql(
    spark, "SELECT SUM(amount) AS total_amount FROM measurements"
)
result.show()
```

sql_file(spark, path) reads the SQL text and passes it to Spark.
An unscoped registration can replace a session view of the same name.
Inside a managed scope, registration rejects existing names instead.
Do not drop any view before all dependent lazy DataFrames are consumed.
Direct calls do not automatically audit. See [Python API Reference](python-api.md).

## Named Datasets

Spark DataFrames are the standard processing objects.

Named datasets are maintained in a Python dictionary.

Configured reading and manipulation use the shared
view.register function to expose named DataFrames
to subsequent SQL statements.

Persistence consumes DataFrames directly and does not
require temporary views.

## Configured Manipulation

Manipulation steps execute in configuration order.

Named results are registered as temporary views and
added to the returned dataset dictionary.

Unnamed results are not registered or retained.

Existing input datasets remain available in the
returned dictionary.

The caller's original dictionary is not modified.

Omitted or empty manipulation definitions perform
no SQL operations.

A failed operation stops subsequent processing.

## Execution Behavior

The manipulation module does not automatically persist, cache or
repartition intermediate datasets. When auditing is enabled, configured
named manipulation results are measured using explicit aggregation,
including the default record count.

Spark retains responsibility for SQL interpretation,
execution planning and lazy evaluation.

Temporary views belong to the Spark session.

For managed temporary view cleanup, enclose both processing and
dependent DataFrame actions in view.scope(spark). SQL statements remain
native; the scope tracks only views registered through view.register
(including core's configured stages). Views created by arbitrary native
SQL or direct Spark calls are not tracked. The caller owns those.

```python
from data_engineering_core import manipulate, view

with view.scope(spark):
    view.register(spark.range(5), "scope_example_measurements")
    result = manipulate.sql(
        spark, "SELECT COUNT(*) AS n FROM scope_example_measurements"
    )
    result.show()
```

This example requires the logical name to be unused in the session.
See [Pipeline Execution](pipeline-execution.md).

Caller-supplied DataFrames must be registered as views
before SQL statements can reference them.

## Operational Integration

Configured SQL steps participate in application logging, operational
auditing and pipeline failure handling, with runtime operation
identifiers when called within a tracked execution. Databricks verified
SQL manipulation, audit persistence and failure association on
28-Dec-2026.

## Remaining Integration

Managed temporary view scope behavior was verified in local Spark
and Databricks on 29-Dec-2026.

- Outstanding sequential and expanded integration checks in the
  development roadmap.

## Governing Decisions

- Decision 012 - SQL-First Data Processing.
- Decision 015 - Native Spark Integration.
- Decision 018 - Pipeline Configuration Contract.
- Decision 023 - Dataset Lifecycle and Persistence.
