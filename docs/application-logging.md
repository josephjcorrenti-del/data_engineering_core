# Application Logging

Application logging records technical processing activity independently
of operational auditing, error reporting and source provenance.

The core uses the Python standard logging library and structured JSON
records. Logging does not require additional Spark actions.

## Configuration

Logging settings may be supplied through project, environment and
pipeline configuration.

```json
{
    "logging": {
        "level": "INFO",
        "console": true,
        "persistent": false,
        "capture_parameters": false,
        "levels": {
            "read": "DEBUG",
            "configuration": "WARNING"
        }
    }
}
```

Settings follow the established configuration precedence.

| Property | Default | Description |
| --- | --- | --- |
| level | INFO | Default logging level |
| console | true | Enable console output |
| persistent | false | Enable persistent JSON Lines output |
| capture_parameters | false | Capture selected input parameters |
| levels | Empty | Namespace-specific logging levels |

The most specific configured namespace takes precedence.

## Pipeline Execution

The pipeline initializes its logging session before preparing
configuration. Execution metadata is initialized before preparation.
Preparation records are buffered until effective logging settings
and metadata are available.

Records are then emitted using the resolved configuration. If preparation
fails before logging settings are resolved, fallback logging is attempted;
persistent application logs are not guaranteed in that case.
If execution metadata initialization itself fails, fallback logging
uses known caller identifiers and validated project identity where
available. It does not attempt execution-specific persistent logging
without an execution ID. Structured error persistence is independent.

The logging session releases its owned handlers when processing
completes or fails.

## Independent Operations

Core processing functions may be executed independently.

A consuming application can initialize logging explicitly:

```python
from data_engineering_core import application_logging, read

config = {
    "logging": {
        "level": "INFO",
        "console": True,
        "capture_parameters": True,
    }
}

with application_logging.session(config):
    dataframe = read.csv(spark, "measurements.csv")
```

An explicit session may accept existing execution metadata to correlate
logs. When omitted, a session generates logging context identifiers;
this is not a complete tracked pipeline execution. See
[Python API Reference](python-api.md).

Without an explicit logging session, instrumented core functions use
the consuming application's existing Python logging configuration.

## Operation Instrumentation

The reusable instrument decorator captures elapsed duration, operation
identity, status and exception information.

```python
from data_engineering_core.application_logging import instrument

@instrument(parameters=("batch_size", "options.header"))
def process(batch_size, options):
    return batch_size
```

Functions retain their original arguments, return values and exceptions.

Parameter capture is disabled by default. Only explicitly selected
parameters are eligible for capture.

Selected values may include scalar values, paths, lists, tuples and
dictionaries. Arbitrary objects are not inspected or serialized.

Nested dictionary entries can be selected using dot-separated names.

Sensitive parameter names receive basic redaction. Developers remain
responsible for excluding sensitive values, including credentials
embedded in strings, paths or URLs.

## Duration Semantics

Durations are measured using a monotonic performance counter and
reported in milliseconds.

Both successful and failed operations report durations.

Spark operations may be evaluated lazily. Reported duration represents
the actual elapsed time of the instrumented Python operation, not
necessarily the total Spark processing time.

Nested operation durations overlap and must not be summed to calculate
total pipeline duration.

## Log Record Schema

Records may contain:

- UTC timestamp.
- Logging level.
- Logger name.
- Message.
- Project, pipeline and environment.
- Batch, execution, correlation and operation identifiers.
- Instrumented function name (operation).
- Operation status.
- Duration in milliseconds.
- Selected input parameters.
- Exception type and stack frames.

Execution-specific fields are included when execution metadata is
available. Processing functions inherit the active runtime operation
UUID4; execution-level functions and preparation records have a null
operation_id. Multiple instrumented function calls may belong to the
same configured processing operation. The log operation field names
the instrumented function; the execution manifest holds the logical
operation name.

Exception messages and source-code contents are not automatically
included in structured exception records.

## Persistent Storage

Persistent logging requires an environment operations.logs location.

For example:

```json
{
    "storage_root": "/Volumes/sandbox",
    "operations": {
        "logs": "operations/logs"
    }
}
```

Files follow this convention:

    <storage_root>/<operations.logs>/<YYYYMMDD>/<execution_id>.jsonl

Each file contains one JSON record per line.

The consuming project owns physical storage, access permissions and
retention policies.

## Reading Logs

Local command-line example:

```bash
cat operations/logs/20261214/*.jsonl
```

Formatted JSON output using jq, if installed:

```bash
jq . operations/logs/20261214/*.jsonl
```

Display operation durations:

```bash
jq '{operation, status, duration_ms}' \
    operations/logs/20261214/*.jsonl
```

Display failed operations:

```bash
jq 'select(.status == "failed")' \
    operations/logs/20261214/*.jsonl
```

Python example:

```python
import json
from pathlib import Path

with Path("execution.jsonl").open(encoding="utf-8") as file:
    for line in file:
        record = json.loads(line)
        print(record["timestamp"], record["message"])
```

Databricks SQL example:

```sql
SELECT
    timestamp,
    level,
    batch_id,
    execution_id,
    correlation_id,
    operation_id,
    operation,
    status,
    duration_ms
FROM read_files(
    '/Volumes/sandbox/operations/logs/',
    format => 'json',
    recursiveFileLookup => true
)
ORDER BY timestamp;
```

Databricks persistent storage compatibility must be verified on the
target compute and Unity Catalog volume.

## Limitations

- Logging context applies to the current Python execution context.
- Spark executor logging is separate from Python driver logging.
- Explicit external logger settings can affect record availability.
- Namespace-specific filtering within a logging session is handled
  by the execution logging router.
- Parameter values captured before effective configuration is
  available are not reconstructed retrospectively.
- Application logging does not guarantee redaction of sensitive
  values in arbitrary application messages.
- Structured error persistence and operational auditing are separate
  core capabilities.
- Logging is not a substitute for native platform monitoring.

## Integration Verification

Verified on Databricks on 15-Dec-2026 using the pigeon_research
development environment and core commit 5247e72.

- 518 passing automated tests.
- Persistent JSON Lines storage in Unity Catalog volumes.
- Successful Bronze and Silver pipeline execution.
- Execution and correlation identifiers.
- Configuration preparation records.
- Operation durations and selective parameter capture.
- Direct SQL access to persisted logs.
- Native Spark ParseException logging and propagation.
- Persistent exception records accessible through SQL.

Initial synthetic integration measurements:

| Pipeline | Duration (ms) | Log records |
| --- | ---: | ---: |
| integration.bronze | 11129.109 | 30 |
| integration.silver | 4036.576 | 34 |

These measurements are integration baselines, not production
scalability benchmarks.

Persistent logging compatibility was verified for the tested
Databricks compute environment.

Additional verification on 28-Dec-2026 (core commit 180f116) confirmed
shared batch and execution identifiers, runtime operation context, and
SQL access to 43 persisted log records for the intentional manipulation
failure. The successful read and failed SQL calls used their respective
operation IDs; execution-level calls had null operation IDs. The
recording of a failure can itself succeed (for example execution.failure),
which must not be interpreted as a successful pipeline.
