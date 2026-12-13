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
dataset names are supported.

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

The execute function expects resolved and validated
configuration.

## Execution Lifecycle

The run function coordinates configuration preparation,
execution initialization, processing and completion.

Successful execution returns a dictionary containing:

- Execution metadata.
- Named DataFrames.

Processing failures stop subsequent stages, update
execution status and propagate the original exception.

Configuration preparation failures occur before execution
metadata is initialized.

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

Execution-scoped isolation and cleanup remain outstanding.

## Integration Status

Configuration-driven Bronze ingestion and Silver SQL
transformation have been demonstrated in Databricks
using synthetic data in the pigeon_research project.

Additional integration and operational capabilities
remain under development.

## Remaining Integration

- Execution logging.
- Operational auditing.
- Failure metadata reporting.
- Secondary reporting failure protection.
- Temporary dataset lifecycle management.
- Remaining Databricks integration verification.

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
