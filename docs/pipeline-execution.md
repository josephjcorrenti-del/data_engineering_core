# Pipeline Execution

## Purpose

Coordinate configuration preparation, data processing
and execution lifecycle management.

## Public Interface

| Function | Responsibility |
| --- | --- |
| pipeline.prepare | Load, resolve and validate configuration |
| pipeline.execute | Coordinate configured processing stages |
| pipeline.run | Manage complete pipeline execution |
| execution.start | Initialize execution metadata |
| execution.success | Record successful completion |
| execution.failure | Record unsuccessful completion |
| execution.operation_manifest | Identify configured operations in order |
| execution.operation | Track operation context and status |
| execution.persist | Persist completed execution metadata |

## Configuration Preparation

The pipeline loads project, environment and pipeline
configuration files.

Project configuration is validated before its directory
settings are used.

Environment selection is explicit.

Configuration precedence and validation are delegated
to the configuration module.

Configuration preparation must succeed before data
processing begins.

Execution-level audit overrides and caller-provided
dataset names are supported. Optional batch_id and correlation_id
arguments to pipeline.run identify related activity without changing
pipeline configuration.

## Processing Coordination

Processing stages execute in the following order:

1. Read.
2. Manipulate.
3. Write.

Each stage is optional.

Omitted or empty processing sections are skipped.

A pipeline containing no processing operations is
rejected during configuration validation.

Processing functionality remains independently callable
through the read, manipulate and write modules.

The execute function expects resolved and validated configuration.
It returns named DataFrames and does not initialize or complete
metadata, configure logging, or persist execution records by itself.
For complete lifecycle management, use run. See
[Python API Reference](python-api.md).

## Execution Lifecycle

The run function initializes execution metadata before configuration
preparation. After successful preparation, it establishes the ordered
operation manifest, configures logging and coordinates processing.

Successful execution returns a dictionary containing:

- metadata: Execution metadata and operation manifest.
- datasets: Named DataFrames.
- audits: Collected audit records, independent of audit persistence.

Processing failures stop subsequent operations and propagate the
original exception. Completed operations retain their status and
persisted audit records; the failed operation is recorded and later
operations remain unexecuted. Spark DataFrames may be lazy: a
successful manifest entry means the configured operation returned without
an observed exception, not that all future actions on its DataFrame
are guaranteed to succeed.

Completed execution metadata is persisted when the environment
execution storage location is configured and can be resolved.
Configuration preparation failures also receive execution metadata,
and failed execution and error records can be persisted when the
required storage configuration has been resolved. Project or
pipeline identity may be unavailable.

Secondary failure-reporting errors do not replace the original
processing exception. See [Execution Metadata](execution-metadata.md)
and [Error Handling](error-handling.md).

## Caller-Provided Datasets

Caller-provided DataFrames may be used as pipeline inputs.

When manipulation is configured, caller-provided datasets
are registered as temporary views.

Caller-provided DataFrames should belong to the supplied
Spark session.

The original dataset dictionary is not modified.

## Temporary Dataset Lifecycle

The pipeline currently uses the supplied Spark session.

Temporary views are not automatically removed.

Execution-scoped isolation and cleanup remain outstanding. An earlier
Spark Connect action does not guarantee that a dependent DataFrame can
still be evaluated after dropping a view. See [Databricks Usage](databricks.md).

## Integration Status

Configuration-driven Bronze ingestion and Silver SQL
transformation have been demonstrated in Databricks
using synthetic data in the pigeon_research project.

On 28-Dec-2026, core commit 180f116 passed 607 unit and 16 local
Spark integration tests. Databricks verified a shared Bronze-to-Silver
batch, five successful operations with matching audit records,
structured logs, execution and error persistence, and a failed
manipulation with an unexecuted write. SQL verified persisted
execution, audit, error and log records.

## Remaining Integration

- Temporary dataset lifecycle management.
- Outstanding integration scenarios and cross-platform verification
  identified in the [Development Roadmap](todo-list.md).

## Governing Decisions

- Decision 012 - SQL-First Data Processing.
- Decision 014 - Environment Configuration.
- Decision 018 - Pipeline Configuration Contract.
- Decision 019 - Pipeline Identification and Execution Metadata.
- Decision 021 - Error Handling and Reporting.
- Decision 023 - Dataset Lifecycle and Persistence.
- Decision 025 - Pipeline Execution and Coordination.

## Getting Started

See [Getting Started](getting-started.md) for installation,
configuration and a complete pipeline example.
