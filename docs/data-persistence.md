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

Configurable schema protection and actual Delta schema
behavior require further implementation and verification.

## Remaining Integration

- Configurable schema protection.
- Application logging.
- Operational auditing.
- Error handling.
- Databricks integration verification.

## Governing Decisions

- Decision 012 - SQL-First Data Processing.
- Decision 014 - Environment Configuration.
- Decision 015 - Native Spark Integration.
- Decision 018 - Pipeline Configuration Contract.
- Decision 023 - Dataset Lifecycle and Persistence.
