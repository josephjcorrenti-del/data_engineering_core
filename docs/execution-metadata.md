# Execution Metadata

## Purpose

Execution metadata identifies individual pipeline executions and
associates related executions and operational records.

The contract follows Architectural Decision 019.

## Metadata Schema

| Property | Type | Description |
| --- | --- | --- |
| project | string | Configured project name |
| pipeline | string | Configured logical pipeline name |
| environment | string | Explicitly selected environment |
| execution_id | string | Unique UUID4 execution identifier |
| correlation_id | string | Identifier associating related executions |
| start_time | string | UTC execution start timestamp |
| end_time | string or null | UTC execution completion timestamp |
| status | string | Current execution status |
| core_version | string | Installed core package version |
| project_git_commit | string or null | Optional project Git commit |
| core_git_commit | string or null | Optional core Git commit |

Timestamps use ISO 8601 with an explicit UTC offset.

Pipeline names may contain hierarchical, dot-separated logical
namespaces. Logical namespaces remain independent of physical
catalog, schema and table names.

Correlation identifiers default to the execution identifier but
may be supplied by the caller to associate related executions.

Git commit identifiers are optional. Runtime execution does not
require access to Git.

## Execution Status

- running: Execution has started.
- success: Execution completed successfully.
- failed: Execution terminated unsuccessfully.

The completion timestamp is null while execution is running.

## Public Interface

The execution module provides the following functions:

- start(): Create execution metadata.
- success(): Record successful completion.
- failure(): Record unsuccessful completion.

The start function consumes resolved configuration and the
explicitly selected environment. Configuration validation and
environment selection remain separate responsibilities.

The success and failure functions update the supplied metadata
dictionary in place.

## Execution Lifecycle

The normal pipeline execution lifecycle will be coordinated by
the execution driver:

    driver()
        start()
        execute()
            read
            manipulate
            write
        success() or failure()

Processing stages are independently executable and are skipped
when not configured.

Individual execution functions remain available to consuming
applications.

The driver and processing coordination will be implemented under
Pipeline Execution.

## Operational Integration

Execution metadata is JSON-serializable and available to the
consuming application.

Logging, auditing and error reporting shall reuse execution
metadata rather than generate independent execution identifiers.

Operation-level status tracking will be established under
Pipeline Execution.

Persistent execution metadata storage and retention remain
project-controlled.

Metadata creation and completion do not perform persistent
storage or configure operational reporting.
