# Error Handling

The core preserves native exceptions and supplements them with
application logging and structured error records.

## Pipeline Behavior

Invalid configuration fails before processing begins.

Read, manipulation and write failures stop pipeline execution.
Successful independent writes are not automatically rolled back.

Complete pipeline execution initializes metadata before configuration
preparation. On failure, the pipeline:

1. Marks execution metadata as failed, with the applicable operation
   status and completion timestamp. Subsequent operations are unexecuted.
2. Persists failed execution metadata when execution storage is configured
   and can be resolved.
3. Creates and persists a structured error record when error storage is
   configured and can be resolved.
4. Propagates the original exception.

Configuration preparation failures can be persisted when the environment
storage configuration has already been resolved. Such failures may have
no resolved pipeline name or operation ID. Earlier successful operation
audit records are not discarded after a subsequent processing failure.

If execution.start itself fails, the pipeline attempts to resolve and
validate the project and selected environment without loading the
pipeline configuration or starting processing. It reports the
initialization failure as an independent structured incident when
error storage is configured and can be resolved. The error record
retains caller-supplied batch, correlation and Git commit identifiers
and any validated project identity, with null values for unavailable
execution metadata. No execution or operation ID is fabricated and
no separate execution metadata file is created. Fallback application
logging is attempted without execution-specific persistent logging.

Secondary error reporting failures do not replace the original
processing or initialization exception.

## Configuration

The consuming project defines error storage in its environment
configuration.

```json
{
    "storage_root": "/Volumes/sandbox",
    "operations": {
        "errors": "operations/errors"
    }
}
```

Error persistence is independent of application logging levels.

If no error storage location is configured, structured records
can still be created and returned to independent callers.

## Error Record Schema

| Field | Description |
| --- | --- |
| schema_version | Error contract version |
| error_id | Unique incident identifier |
| timestamp | UTC error timestamp |
| classification | Error classification |
| operation | Applicable instrumented function or reported operation name |
| message | Safe diagnostic message |
| execution | Applicable execution metadata snapshot, including batch, execution, correlation and runtime operation identifiers; unavailable fields are null for initialization failures |
| exception | Native exception type and stack frames |
| details | Additional project-supplied information |

Native exception messages are not automatically persisted.

Developers must ensure that explicitly supplied messages and
details do not contain sensitive information.

## Storage

Error records use the following naming convention:

    <storage_root>/<operations.errors>/<YYYYMMDD>/
        <execution_id>_<error_id>.json

An initialization failure without an execution ID uses the same
directory with the filename:

    uninitialized_<error_id>.json

The schema version remains 1. For these incidents, execution_id,
operation_id, pipeline, start_time, end_time and core_version are
null; batch_id and correlation_id are retained when supplied by the
caller. The incident timestamp and error_id identify the failure.
Reports should retain such incidents even though they cannot be
joined to an execution record.

Each incident is stored separately. Existing incident files are
not overwritten.

Physical storage, permissions and retention remain the
responsibility of the consuming project.

## Independent Error Reporting

```python
from data_engineering_core import error_reporting

record = error_reporting.report(
    config,
    metadata,
    classification="data_quality",
    operation="validate.measurements",
    message="Invalid measurement count",
    details={"invalid_count": 5},
)
```

The common error schema supports technical and data quality
records. Data quality rules and response policies are separate
project-controlled capabilities.

## Reading Errors

Python example:

```python
import json

record = json.loads(path.read_text(encoding="utf-8"))
print(record["message"])
```

Databricks SQL example:

```sql
SELECT
    timestamp,
    classification,
    operation,
    message,
    execution.batch_id,
    execution.execution_id,
    execution.correlation_id,
    execution.operation_id,
    exception.type
FROM read_files(
    '/Volumes/sandbox/operations/errors/*/*.json',
    format => 'json',
    multiLine => true
)
ORDER BY timestamp DESC;
```

## Limitations

- Failure persistence requires the applicable operational storage
  location to be resolvable. Invalid or missing project/environment
  configuration or inaccessible storage can prevent persistence.
- The early failure path covers exceptions from execution.start
  inside pipeline.run, not package import failures or failures before
  pipeline.run enters its logging session.
- Operation identification from native tracebacks is best effort.
- Independent error reporting callers must supply applicable
  execution metadata.
- Automatic retries and cross-destination rollback are not provided.

## Integration Verification

Verified on Databricks on 15-Dec-2026 using the pigeon_research
development environment.

- 538 passing automated tests.
- Native Spark ParseException propagation.
- Failed pipeline execution metadata.
- Identification of the failed manipulate.sql operation.
- Structured JSON persistence in Unity Catalog volumes.
- Exclusive file creation.
- Matching execution and correlation identifiers across
  application logs and error records.
- SQL access using read_files with multiline JSON enabled.

Error persistence completed in 452.315 milliseconds during
the synthetic integration test.

Compatibility was verified on the tested Databricks compute
environment.

Additional verification on 28-Dec-2026 (core commit 180f116) confirmed:

- Missing pipeline configuration propagated FileNotFoundError and
  persisted failed execution and error metadata with null operation ID.
- Invalid SQL propagated AnalysisException and associated the error
  record with the failed manipulation UUID.
- The manifest retained a successful read, failed manipulation and
  unexecuted write; the read audit survived the failure.
- The persisted execution, error, audit and log records were accessible
  independently through SQL.

Initialization failure reporting was verified through 11 focused
automated tests, including normal execution and preparation regression
checks. Databricks verification passed on 29-Dec-2026.

Schema inference can place empty objects such as details in rescued
data. Operational reporting should define appropriate schemas rather
than assume every field is inferred from every record.
