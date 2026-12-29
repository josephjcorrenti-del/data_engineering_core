# Operational Auditing

Use audit records to reconcile processing volumes and control totals.
Auditing is separate from technical logging, data quality enforcement and
source provenance. It does not automatically reject a count or total
mismatch; the consuming project defines reconciliation policies.

## Enable auditing

Auditing is enabled by default for configured operations with execution
metadata. Audit records are returned by successful pipeline.run calls;
persistence is disabled by default.

Set common settings in project, environment or pipeline configuration:

```json
{
    "audit": {
        "enabled": true,
        "persistent": true,
        "verify_destination": false
    }
}
```

Persistent auditing also requires an environment storage location, e.g.
`"operations": {"audits": "operations/audits"}` with
`"storage_root": "/Volumes/sandbox"`.

| Property | Type | Default | Purpose |
| --- | --- | --- | --- |
| enabled | Boolean | true | Collect configured operation metrics |
| persistent | Boolean | false | Write a separate audit JSON file |
| verify_destination | Boolean | false | Re-read a write destination and collect its metrics |
| metrics | Object of string to string | Empty | Additional named SQL aggregation expressions |

The configuration precedence is core, project, environment, pipeline,
operation, then execution override (highest priority). At each
project/environment/pipeline level, read/write defaults and their applicable
format-specific audit settings override that level's top-level audit
settings. Metric objects merge by name, not by wholesale replacement.
An empty object does not clear inherited metrics. Disable auditing with
`enabled: false`; no audit record is created for that operation.

## Configure control totals

Use operation-specific expressions when columns or data types differ between
stages. This example can be placed in a write definition for a named
DataFrame with numeric amount values:

```json
{
    "source": "standardized",
    "type": "table",
    "location": "silver.example_measurements",
    "audit": {
        "metrics": {
            "total_amount": "SUM(amount)",
            "minimum_amount": "MIN(amount)",
            "maximum_amount": "MAX(amount)",
            "average_amount": "AVG(amount)"
        },
        "verify_destination": true
    }
}
```

The automatically added record_count uses COUNT(*), not COUNT(column).
Use a suitable CAST in an expression if the source preserves numbers as
strings. Use SQL aggregates that return a single value. Invalid expressions
or unsupported metric values can fail the operation. Reserved names are
record_count, committed_record_count, destination_record_count,
delta_version, output_bytes, files_written, files_removed, bytes_removed
and any name beginning with destination_ (case-insensitively). Metric names
must also be unique ignoring case.

An unnamed SQL step has no named result to audit. Configured reads and
named SQL results aggregate explicitly; ordinary direct read/write/SQL
wrappers do not automatically create an audit record.

## Interpret counts

| Metric | Meaning |
| --- | --- |
| record_count (read/manipulate) | Records in the input or named result at the time of collection |
| record_count (write) | Submitted DataFrame records measured by Observation or aggregation |
| committed_record_count | numOutputRows from the identified Delta transaction, when available |
| destination_record_count | Records in the re-read destination, when requested |
| destination_total_amount | Example custom control total on the re-read destination |

Observation collects submitted metrics during a supported write; when
no observation handle is available or its returned metric names are
incomplete, explicit aggregation is used. Native observation errors
can still propagate. The ignore mode uses
explicit aggregation before writing to avoid waiting on an observation
for a no-op write. Other native no-op behavior remains a verification
item. Aggregation and destination verification can require additional
Spark actions and I/O.

A Delta write receives a unique write_id. When auditing Delta writes,
the core wraps userMetadata in JSON containing audit_write_id and
user_metadata. History is matched using audit_write_id, not simply the
latest transaction. If the matching transaction or a metric is absent,
the corresponding history metric is unavailable. Two matching commits
raise an error. Delta metrics are not collected for non-Delta writes.

Submitted rows, rows committed and the destination's total row count are
not interchangeable. For example, an append of three rows to a destination
containing ten may have submitted and committed counts of three and a
destination count of thirteen. Do not sum overlapping stages or compare
append counts to whole-table counts without defining the intended grain.

## Inspect records

```python
for record in result["audits"]:
    count = record["metrics"]["record_count"]
    print(record["operation"], record["dataset"], count)
```

Each record uses schema_version 1 and contains audit_id (UUID4),
timestamp (UTC), execution (applicable project, environment, pipeline,
batch_id, execution_id, correlation_id, operation_id), operation
(read/manipulate/write), dataset, location and metrics. write_id is
included for audited writes. Each metric contains:

```json
{
    "value": 3,
    "method": "aggregation",
    "status": "available"
}
```

Methods include aggregation, observation, delta_history and
destination_aggregation. An unavailable metric has null value and
status unavailable; an available SQL null (e.g. SUM over empty data)
has status available. An available zero is not null or unavailable.
Decimal values are persisted as strings to preserve precision; dates
and datetimes use ISO strings. Cast persisted values explicitly before
numeric SQL aggregation where necessary.

Persistent files use
`<storage_root>/<operations.audits>/<UTC YYYYMMDD>/<audit_id>.json`.
Each record is written separately with exclusive creation.

In Databricks, query persisted records (substitute your environment and
execution ID):

```sql
SELECT
    execution.pipeline,
    execution.execution_id,
    execution.operation_id,
    operation,
    dataset,
    metrics.record_count.value AS record_count,
    metrics.record_count.status AS count_status
FROM read_files(
    '/Volumes/sandbox/operations/audits/*/*.json',
    format => 'json', multiLine => true
)
WHERE execution.execution_id = '<execution-id>';
```

For the execution-to-audit join, see
[Getting Started](getting-started.md). For history metrics that are not
present in every record, inspect the effective schema before selecting
the optional fields.

## Independent use

```python
from data_engineering_core import audit, execution

metadata = execution.start(config, "dev")
settings = {"metrics": {"total_amount": "SUM(amount)"}}
metrics = audit.aggregate(dataframe, settings)
record = audit.record(
    config, metadata, settings, "read", "measurements",
    "sandbox.bronze.measurements", metrics,
)
```

Here config is resolved configuration and dataframe is the measured
DataFrame. This explicit record has no runtime operation ID unless
called within a tracked operation. The caller owns the execution
lifecycle and can set persistent to true in settings if storage is
configured. A direct record() call uses the caller's settings and does
not independently check enabled or resolve configuration.

See [Python API Reference](python-api.md) for the lower-level functions.

## Failures and limitations

Audit collection or persistence failures propagate; they can fail a
pipeline even after a write has committed. Earlier successful writes
and audit files are not rolled back. Destination verification currently
uses native read options from the write definition for files; separate
reader options/schemas for CSV destinations are not implemented.
Read-back verification measures the visible destination, not an isolated
snapshot guaranteed to exclude concurrent writes.

Databricks verification on 28-Dec-2026 measured two writes with five
submitted and five committed records. A later native control test showed
that the initial CREATE TABLE AS SELECT operation could omit userMetadata;
see [Databricks Usage](databricks.md). Do not interpret absent history
metrics as data loss or as zero committed rows.

See [Pipeline Configuration](pipeline-configuration.md),
[Execution Metadata](execution-metadata.md) and
[Error Handling](error-handling.md).
