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
An independently registered view can replace a session view of the same
name; do not drop it before all dependent lazy DataFrames are consumed.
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

Execution-scoped view management and cleanup will be
addressed through pipeline execution.

Caller-supplied DataFrames must be registered as views
before SQL statements can reference them.

## Operational Integration

Configured SQL steps participate in application logging, operational
auditing and pipeline failure handling, with runtime operation
identifiers when called within a tracked execution. Databricks verified
SQL manipulation, audit persistence and failure association on
28-Dec-2026.

## Remaining Integration

- Temporary view lifecycle management.
- Outstanding sequential and expanded integration checks in the
  development roadmap.

## Governing Decisions

- Decision 012 - SQL-First Data Processing.
- Decision 015 - Native Spark Integration.
- Decision 018 - Pipeline Configuration Contract.
- Decision 023 - Dataset Lifecycle and Persistence.
