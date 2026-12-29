# Source Provenance

Source provenance describes where acquired data came from and how to
identify the exact file contents. It is independent of processing
lineage, operational auditing and data quality. Acquisition and original
file preservation remain the consuming project's responsibilities.

No Spark session is required. Provenance is not automatically generated
by pipeline.run and is not mandatory for every processing operation.

## Create a record

After acquiring a file, record its source and the actual acquisition
timestamp if known. The following example assumes the synthetic CSV from
[Getting Started](getting-started.md) exists:

```python
from data_engineering_core import provenance

path = "/Volumes/sandbox/bronze/source_files/example.csv"

record = provenance.record(
    source_name="example.measurements",
    source_location=path,
    original_filename="example.csv",
    acquisition_method="synthetic_test_fixture",
    file_path=path,
)
print(record["file"]["checksum"])
```

If an actual acquisition timestamp was captured, supply it as
acquisition_timestamp (a timezone-aware datetime or ISO 8601 string).
Do not substitute the record creation time for an unknown acquisition
time. Omitted optional information is stored as null.

| Argument | Type | Default / meaning |
| --- | --- | --- |
| source_name | String | Required; nonempty source identifier |
| source_location | String or None | None; source URI or original location |
| source_version | String or None | None; edition, release or source version |
| original_filename | String or None | None; original name |
| source_references | List of strings or None | None; citations, page/table identifiers or URLs |
| acquisition_timestamp | Aware datetime, ISO string or None | None; normalized to UTC |
| acquisition_method | String or None | None; project-defined acquisition method |
| file_path | Path, string or None | None; accessible file to checksum |
| checksum_algorithm | String | sha256; supported fixed-length hashlib algorithm |
| metadata | Dictionary or None | None; existing execution metadata |

Optional strings, if supplied, must be nonempty. References, when
supplied, must be a list of nonempty strings. Invalid timestamps,
unsupported algorithms and filesystem errors propagate.

## Persist and verify

To retain records independently of application logs, configure
`operations.provenance` in the environment and pass resolved
configuration to record:

```python
record = provenance.record(
    config,
    persistent=True,
    source_name="example.measurements",
    file_path=path,
    acquisition_method="synthetic_test_fixture",
)
saved_path = provenance.provenance_path(config, record)

import json

assert json.loads(saved_path.read_text(encoding="utf-8")) == record
assert provenance.checksum(path) == record["file"]["checksum"]
```

The persistent option defaults to false; with persistent true,
configuration is required. The environment determines physical storage.
Each record is formatted JSON written with exclusive file creation to
`<storage_root>/<operations.provenance>/<UTC YYYYMMDD>/<provenance_id>.json`,
using the creation date. Parent directories are created as needed.
Calling persist twice on the same record raises FileExistsError rather
than overwriting the first record. These functions do not copy or
delete source files.

checksum(path, algorithm="sha256") returns a dictionary containing
algorithm and value (hex digest), calculated incrementally from actual
file bytes. Matching checksums verify equality of bytes, not the
authenticity or scientific reliability of an external source.

## Associate with a pipeline

Supply metadata=result["metadata"] to record or create_record to
associate the record with the existing execution. For a particular
operation, supply an applicable runtime operation ID from that execution:

```python
metadata = dict(result["metadata"])
read_operation = next(
    op for op in metadata["operations"] if op["operation"] == "read"
)
metadata["operation_id"] = read_operation["operation_id"]
linked = provenance.create_record(
    source_name="example.measurements",
    file_path=path,
    metadata=metadata,
)
```

The example links the record to the first read operation of the tutorial.
Use the actual applicable operation for other pipelines. Acquisition may
occur before a pipeline exists; it is valid to record provenance with
all execution fields null. No fabricated identifiers are needed.

## Record structure

| Field | Contents |
| --- | --- |
| schema_version | 1 |
| provenance_id | Unique UUID4 |
| creation_timestamp | UTC record creation timestamp |
| source | name, location, version, original_filename, references |
| acquisition | timestamp (UTC or null), method |
| file | location and checksum (algorithm/value), or null values |
| execution | project, environment, pipeline, batch_id, correlation_id, execution_id, operation_id |

Store source location separately from file location: the source may be a
remote publication URL, and the file may be a local copy. A transcription
or derived file needs its own provenance and checksum; the original
file's digest must not be reused for a different file.

## Read records in Databricks

```sql
SELECT provenance_id, creation_timestamp, source.name,
       source.version, acquisition.timestamp, acquisition.method,
       file.location, file.checksum.algorithm, file.checksum.value,
       execution.execution_id, execution.operation_id
FROM read_files(
    '/Volumes/sandbox/operations/provenance/*/*.json',
    format => 'json', multiLine => true
)
ORDER BY creation_timestamp DESC;
```

The location is illustrative. Use the configured provenance volume.
Databricks verification on 28-Dec-2026 confirmed independent recording,
SHA-256 calculation, persisted JSON and association with a successful
Bronze read operation.

See [Python API Reference](python-api.md) and
[Environment Configuration](environment.md).
