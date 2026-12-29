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

Configuration-driven preparation enforces local path boundaries after
resolving symbolic links: project configuration and its configured
directories stay within the project root; pipeline configuration stays
within the pipeline directory; configured SQL files stay within the
project root. An escaping path raises ValueError before processing.
Independent SQL file and JSON readers remain unrestricted by this
configuration-driven policy.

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

If execution.start fails before returning metadata, pipeline.run
attempts to resolve validated project/environment storage independently
of pipeline preparation and persists a structured error incident if
possible. No processing or execution metadata persistence is attempted;
unavailable execution identifiers remain null. See
[Error Handling](error-handling.md).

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

Pipeline execution uses the supplied Spark session. A returned
DataFrame may still need temporary views for lazy evaluation, even
after a successful action in Spark Connect.

For new pipelines, explicitly manage the complete lifetime of views:

```python
from data_engineering_core import pipeline, view

with view.scope(spark):
    result = pipeline.run(
        spark=spark,
        project_root=project_root,
        project_config="config/project.json",
        environment_name="dev",
        pipeline_config="example.json",
    )
    # Complete dependent DataFrame actions before the scope exits.
    result["datasets"]["standardized"].show()

# Metadata, audit records and independently persisted tables remain usable.
print(result["metadata"]["status"])
```

- The scope uses native createTempView, not createOrReplaceTempView,
  to reject existing names without replacing them. Cleanup drops only
  successfully registered names, in reverse order.
- A managed scope covers core's configured reads, named SQL results,
  caller-provided views registered for manipulation and independent
  view.register calls. It does not track raw Spark or SQL-created views.
- Unscoped calls retain existing caller-managed registration. Do not
  expect automatic cleanup when pipeline.run returns.
- Use a separate scope for a subsequent pipeline that reuses names.
  Related pipelines can use the same batch ID across scopes. Avoid
  nested scopes or overlapping work in the same shared session.
- Do not replace, drop or reuse owned view names during the scope.
  A cleanup attempt does not remove physical tables or persisted
  output files. If registration or cleanup fails due to lost
  connectivity, the caller may need to inspect the session for orphaned
  views. The scope never enumerates and deletes arbitrary views.
- On processing failure, cleanup is attempted without replacing the
  original exception. On otherwise normal exit, the first native
  cleanup exception propagates after other owned views are attempted.
  Cleanup is separate from pipeline execution metadata and may occur
  after the pipeline logging session closes. A cleanup failure is
  logged through the current Python logging configuration; it does not
  rewrite an already completed pipeline record.

Consume all dependent DataFrames inside the scope; a count/show action
does not make later lazy actions safe after exit. Read persisted
destinations afresh if results are needed later. See
[Databricks Usage](databricks.md) for native verification.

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

Managed temporary view scopes were verified in local Spark and
Databricks on 29-Dec-2026.

- Outstanding integration scenarios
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
