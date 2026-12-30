# Data Persistence

## Purpose

Provide reusable persistence capabilities through native
Spark interfaces independently of data manipulation.

## Public Interface

| Function | Responsibility |
| --- | --- |
| write.file | Write any native Spark file format |
| write.csv | Write CSV data |
| write.json | Write JSON data |
| write.parquet | Write Parquet data |
| write.delta | Write Delta data |
| write.table | Write a catalog table |
| write.outputs | Persist configured named datasets |

Format-specific writers delegate to the general file writer.

Individual writers accept Spark DataFrames.

## Native Spark Integration

Native writer parameters and options are passed through
to Spark.

Native write modes and partitionBy are supported.

Overwrite is the current default write mode.

Delta is the current default catalog table format.

Native Spark exceptions propagate to the caller.

## Examples

```python
from data_engineering_core import write

# Replace a dedicated development table only when intended.
write.table(
    dataframe,
    "sandbox.silver.example_measurements_copy",
    mode="overwrite",
)
# Requires the development example_exports volume to exist.
# Spark writes a directory of part files, not necessarily one CSV.
write.csv(
    dataframe,
    "/Volumes/sandbox/silver/example_exports/example_csv",
    mode="error",
    options={"header": True},
)
```

Direct writes do not automatically audit. Native modes and options
depend on the compute environment. See [Python API Reference](python-api.md)
and [Databricks Usage](databricks.md).

## Location Resolution

Configured file destinations are resolved against the
environment storage root.

Configured table destinations are resolved against the
environment catalog.

Direct writer calls accept physical destinations.

Shared location resolution is provided by location.py.

## Configured Outputs

write.outputs consumes named DataFrames and resolved
pipeline configuration.

Output source references are case-insensitive.

Configured outputs are processed in configuration order.

Omitted or empty output definitions perform no writes.

Persistence does not perform data manipulation.

A failed write stops subsequent processing.

Previously successful writes are not automatically
rolled back.

## Schema Management

Native schema management options are supported.

The core does not automatically enable overwriteSchema
or mergeSchema.

Initial schema protection uses native Delta schema enforcement.
Explicit overwriteSchema and mergeSchema options remain available.
Databricks verification of incompatible changes, unauthorized columns
and explicitly authorized schema replacement is documented in
Decision 023. Strict schema equality is not imposed by the core.

## Operational Integration

Configured writes participate in application logging, operational
auditing and pipeline failure handling. Supported writes use Spark
Observation for submitted metrics and correlated Delta history for
committed metrics. Optional destination verification is independent.
Audit failures propagate without automatic rollback of completed writes.
Missing matching Delta history metadata means unavailable metrics, not
zero rows. See [Operational Auditing](operational-auditing.md).

Databricks verification on 28-Dec-2026 confirmed two Delta writes with
five submitted and five committed records each, with audit records
matched to the corresponding runtime operation identifiers.

## Remaining Integration

- Expanded schema protection policies, write mode coverage and other
  integration requirements identified in the development roadmap.

## Governing Decisions

- Decision 012 - SQL-First Data Processing.
- Decision 014 - Environment Configuration.
- Decision 015 - Native Spark Integration.
- Decision 018 - Pipeline Configuration Contract.
- Decision 023 - Dataset Lifecycle and Persistence.
