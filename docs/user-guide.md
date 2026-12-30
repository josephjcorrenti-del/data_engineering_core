# Data Engineering Core - User Guide

Data Engineering Core supplies reusable Python interfaces for native
Spark reads, SQL manipulation, writes and configuration-driven pipelines.
Consuming projects own the SQL, configuration, data models, infrastructure,
quality policies, retention and scheduling. Core is not an orchestration
platform or a data warehouse model.

## Choose how to use core

- Start with [Getting Started](getting-started.md) for a working
  read/manipulate/write example.
- Use [Databricks Usage](databricks.md) to install the core and prepare
  compute, storage and catalog permissions.
- Call independent [Python APIs](python-api.md) when you need individual
  processing functions or wish to build your own orchestration.
- Use pipeline.prepare to inspect effective configuration before running.
  Use pipeline.run for complete execution, auditing, metadata and failure
  reporting. For new pipelines, use view.scope(spark) to manage
  temporary views through processing and consumption. Direct functions
  retain native Spark exceptions and do not
  establish a complete pipeline execution lifecycle.

## Configuration

| Guide | What it covers |
| --- | --- |
| [Configuration Reference](configuration-reference.md) | All configuration scopes, property types, defaults and resolution |
| [Project Configuration](project-configuration.md) | Shared project settings and directory paths |
| [Environment Configuration](environment.md) | Catalog, storage and operational record locations |
| [Pipeline Configuration](pipeline-configuration.md) | Read, manipulate and write definitions |
| [Configuration Precedence](configuration-precedence.md) | Override and merge rules |

## Processing

| Guide | What it covers |
| --- | --- |
| [Data Access](data-access.md) | Independent and configured file/table readers |
| [Data Manipulation](data-manipulation.md) | SQL files, SQL statements and named temporary views |
| [Data Persistence](data-persistence.md) | Independent and configured writers, schema behavior |
| [Pipeline Execution](pipeline-execution.md) | Complete or stage-by-stage execution and failures |
| [Python API Reference](python-api.md) | Signatures, parameters, defaults and return values |

## Operational monitoring

| Guide | What question it answers |
| --- | --- |
| [Application Logging](application-logging.md) | What function ran, how long did it take and what failed? |
| [Execution Metadata](execution-metadata.md) | What batch, pipeline and operation ran and what was its status? |
| [Operational Auditing](operational-auditing.md) | How much data was read, submitted, committed or observed at the destination? |
| [Error Handling](error-handling.md) | What failed and how can I diagnose it? |
| [Source Provenance](source-provenance.md) | Where did the original source come from and what exact bytes were acquired? |

The execution ID identifies a single pipeline invocation; the batch ID
groups related invocations. An optional correlation ID is a caller-defined
business or external tracking value. The runtime operation ID identifies
one configured operation in a specific execution, distinct from its
logical name. Use execution_id and operation_id to join operational
records, not the logical name alone. Acquisition may legitimately have
no execution association.

See [Troubleshooting](troubleshooting.md) for known limitations and
common failures. Contributors should use
[Developer Setup and Distribution](developer-setup.md).
