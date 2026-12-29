# Execution Metadata

## Purpose

Execution metadata identifies individual pipeline executions and
associates related executions and operational records.

The contract follows Architectural Decision 019.

## Metadata Schema

| Property | Type | Description |
| --- | --- | --- |
| project | string or null | Configured project name, when available |
| pipeline | string or null | Configured logical pipeline name, when available |
| environment | string | Explicitly selected environment |
| execution_id | string | Unique UUID4 execution identifier |
| batch_id | string | Shared batch identifier; UUID4 when generated |
| correlation_id | string or null | Optional caller-defined association |
| operation_id | string or null | Active runtime operation UUID4; null outside processing |
| operations | array | Ordered operation manifest |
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

Batch identifiers may be supplied by the caller to group related
executions. When omitted, the core generates a UUID4. Each execution
receives a separate UUID4 regardless of its batch.

Correlation identifiers are optional caller-defined strings and remain
null when omitted. They are independent of batch and execution IDs.

Project and pipeline names can be null during configuration preparation
failures, when their identities have not yet been resolved.

Git commit identifiers are optional. Runtime execution does not
require access to Git.

## Operation Manifest

Each configured read, manipulation and write operation receives a
unique runtime UUID4. Manifest entries contain:

| Property | Type | Description |
| --- | --- | --- |
| operation_id | string | Unique runtime operation UUID4 |
| sequence | integer | One-based processing order |
| operation | string | read, manipulate or write |
| name | string | Configured input/output name, or manipulation result name (SQL path if unnamed) |
| status | string | unexecuted, success or failed |

Logical names remain distinct from runtime identifiers. The same logical
operation can be compared across executions using the project, pipeline,
operation type and logical name (and sequence where needed).

Operations begin as unexecuted. Successful and failed operations are
recorded, and subsequent operations remain unexecuted after a failure.
Operation context is restored when processing leaves an operation; completed
execution records have a null top-level operation_id.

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
- operation_manifest(): Identify configured processing operations in order.
- operation(): Track an individual processing operation and its context.
- persist(): Persist completed execution metadata.

The start function accepts configuration and the explicitly selected
environment, plus optional batch, correlation and Git commit identifiers.
It can initialize metadata before the configuration is resolved.
Configuration validation and environment selection remain separate
responsibilities.

The success and failure functions update the supplied metadata
dictionary in place. See [Python API Reference](python-api.md)
for full signatures.

## Execution Lifecycle

The normal pipeline execution lifecycle is coordinated by pipeline.run:

    pipeline.run()
        execution.start()
        pipeline.prepare()
        establish operation manifest and logging context
        pipeline.execute()
            read
            manipulate
            write
        execution.success() or execution.failure()
        execution.persist() when configured
        report failure when applicable and error storage is configured

Processing stages are independently executable and are skipped
when not configured.

Individual execution functions remain available to consuming
applications.

Preparation failures are represented as failed executions even when
no processing operations have been resolved. Persistence requires a
resolved operational storage location.

If execution.start fails, no completed execution metadata exists.
Best-effort error reporting may persist an independent incident with
null execution_id and operation_id, rather than creating a fabricated
execution record. Caller-supplied batch and correlation identifiers
remain available. See [Error Handling](error-handling.md).

## Operational Integration

Execution metadata is JSON-serializable and available to the
consuming application.

Logging, auditing, error reporting and optionally source provenance
reuse applicable batch, execution, correlation and operation identifiers.
Execution-level records may have no active operation identifier.

Metadata creation and completion do not themselves persist records.
pipeline.run persists completed metadata when environment.operations.executions
is configured and its location can be resolved. Independent callers may
call execution.persist explicitly.

## Persistent Storage

Completed success or failed executions use versioned JSON (schema_version
1), one file per execution:

    <storage_root>/<operations.executions>/<YYYYMMDD>/<execution_id>.json

The directory uses the UTC execution start date. Exclusive file creation
prevents overwriting existing execution records. Storage, permissions and
retention remain project-controlled.

If execution persistence fails during successful processing, the failure
propagates rather than reporting a successful run. Secondary persistence
failures during failure handling do not replace the original exception.

## Reading Execution Metadata

Databricks SQL example (adjust the date and storage location):

```sql
SELECT
    e.batch_id,
    e.execution_id,
    e.pipeline,
    e.status AS execution_status,
    o.sequence,
    o.operation_id,
    o.operation,
    o.name,
    o.status AS operation_status
FROM read_files(
    '/Volumes/sandbox/operations/executions/20261228/',
    format => 'json',
    multiLine => true
) e
LATERAL VIEW explode(e.operations) ops AS o
ORDER BY e.start_time, o.sequence;
```

Use the unexpanded execution records to include preparation failures
with empty operation manifests. Join operation-level audit and error
records using their execution.execution_id and execution.operation_id
fields; logs expose those fields at the top level. Batch IDs group
related executions. Optional correlation IDs are not unique keys.

## Integration Verification

Verified on 28-Dec-2026 in the pigeon_research development environment
using core commit 180f116. The local suite passed 607 unit and 16 Spark
integration tests. Databricks verification included a shared batch with
two executions and five successful operations, persisted metadata, SQL
audit joins, preparation failure persistence and failed manipulation
status tracking. The tests used synthetic integration data.
