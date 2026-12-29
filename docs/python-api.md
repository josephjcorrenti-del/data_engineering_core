# Python API Reference

Import functions from the installed data_engineering_core package.
Signatures below describe the current implementation. Any denotes a
native Spark or dynamic Python object. Keyword-only parameters follow
*. Return types reflect source annotations; where no source annotation
exists, the behavior is described in the accompanying notes. For complete
examples use the linked user guides. These are Python functions, not
additional JSON properties.

Use pipeline.run for ordinary configuration-driven jobs; call the
lower-level functions only when you need the additional control.

## Pipeline execution: pipeline

See [Pipeline execution](pipeline-execution.md).

Use run for the complete lifecycle. project_root is the consuming project
directory; project_config identifies its project JSON file;
environment_name is the explicit JSON stem; pipeline_config identifies
a file within the configured pipeline directory. Relative paths are
recommended; absolute configuration arguments remain permitted inside
their designated directories. Preparation rejects paths resolving
outside these boundaries, including symbolic links. spark is the
supplied Spark session. datasets maps
caller-defined names to DataFrames from that session; available_datasets
is the collection of those names passed to prepare. audit_override is
an execution-specific audit settings dictionary. batch_id groups related
runs (generated if None); correlation_id and the two Git commit strings
are optional. _resolved is an internal preparation accumulator, not an
application argument.

prepare returns a validated configuration dictionary (no data processing).
execute expects already resolved configuration and returns named
DataFrames. It does not initialize, complete or persist execution
metadata, configure logging or report pipeline failures by itself.
run returns metadata, datasets and audits on success and re-raises
failures; it manages logging and configured operational persistence.
Invalid configuration raises validation errors before processing; native
Spark or storage exceptions propagate. The caller may use
audit_records to collect records in a supplied list when executing
independent configured stages.

```python
from data_engineering_core import pipeline
```

```text
pipeline.prepare(
    project_root: str | Path,
    project_config: str | Path,
    environment_name: str,
    pipeline_config: str | Path,
    *,
    audit_override: dict[str, Any] | None = None,
    available_datasets: Collection[str] = (),
    _resolved: dict[str, Any] | None = None,
) -> dict[str, Any]
```
Load, resolve and validate pipeline configuration.

```text
pipeline.execute(
    spark: Any,
    config: dict[str, Any],
    project_root: str | Path,
    datasets: dict[str, Any] | None = None,
    *,
    metadata: dict[str, Any] | None = None,
    audit_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]
```
Execute configured processing stages in order.

```text
pipeline.run(
    spark: Any,
    project_root: str | Path,
    project_config: str | Path,
    environment_name: str,
    pipeline_config: str | Path,
    *,
    datasets: dict[str, Any] | None = None,
    audit_override: dict[str, Any] | None = None,
    batch_id: str | None = None,
    correlation_id: str | None = None,
    project_git_commit: str | None = None,
    core_git_commit: str | None = None,
) -> dict[str, Any]
```
Prepare and execute a complete pipeline.

## Configuration: configuration

See [Configuration](configuration-reference.md).

path identifies a JSON file containing a top-level object.
project/environment/pipeline are the corresponding unmerged documents;
available_datasets names existing caller-provided inputs. Resolution
returns a new dictionary without modifying source documents. Validation
functions return None on success or raise ValueError for invalid
structure/relationships. validate_configuration checks structural and
cross-document requirements; validate_effective_configuration checks the
resolved processing contract and required storage. File and JSON decoding
errors propagate. audit_override is a run-specific audit settings object.

```python
from data_engineering_core import configuration
```

```text
configuration.load(path: str | Path) -> dict[str, Any]
```
Load a JSON configuration file.

```text
configuration.validate_project(config: dict[str, Any]) -> None
```
Validate the project configuration structure.

```text
configuration.validate_environment(config: dict[str, Any]) -> None
```
Validate the environment configuration structure.

```text
configuration.validate_pipeline(config: dict[str, Any]) -> None
```
Validate the pipeline configuration structure.

```text
configuration.validate_configuration(
    project: dict[str, Any],
    environment: dict[str, Any],
    pipeline: dict[str, Any],
) -> None
```
Validate configuration documents and their relationships.

```text
configuration.resolve_configuration(
    project: dict[str, Any],
    environment: dict[str, Any],
    pipeline: dict[str, Any],
    *,
    audit_override: dict[str, Any] | None = None,
    available_datasets: Collection[str] = (),
) -> dict[str, Any]
```
Resolve project, environment and pipeline configuration.

```text
configuration.validate_effective_configuration(
    config: dict[str, Any],
    *,
    available_datasets: Collection[str] = (),
) -> None
```
Validate resolved configuration before processing.

## Environment selection: environment

See [Environment selection](environment.md).

environment is the explicit case-sensitive selection; available_environments
is the collection of allowed names. config_directory is the directory
containing JSON files, relative to the working directory or absolute.
Selection errors raise ValueError; missing directories raise
FileNotFoundError. The resolved path is absolute and contents are not
loaded.

```python
from data_engineering_core import environment
```

```text
environment.resolve_environment(
    environment: str | None,
    available_environments: Collection[str],
) -> str
```
Resolve an explicitly selected execution environment.

```text
environment.resolve_environment_config(
    environment: str | None,
    config_directory: str | Path,
) -> Path
```
Resolve the configuration file for a selected environment.

## Location helpers: location

See [Location helpers](environment.md).

storage_root and catalog come from environment configuration. location
is a relative file path or schema.table. These two helpers concatenate
strings; they do not validate paths, check existence or create storage.
Use validated configuration for environment-relative operations.

```python
from data_engineering_core import location
```

```text
location.file(storage_root: str, location: str) -> str
```
Resolve a relative storage location against its storage root.

```text
location.table(catalog: str, location: str) -> str
```
Resolve a logical table location against its catalog.

## Data access: read

See [Data access](data-access.md).

spark is a Spark session; path is a physical file location, name a physical
table name and format a native Spark format. options supplies a dict of
native reader options. Extra parameters are forwarded to Spark (e.g.
schema=...). Format-specific helpers delegate to file. table merges
options with extra parameters, with explicit parameters winning. Spark
readers return lazy DataFrames; native failures may occur on later actions.
json_as_dict is a filesystem JSON reader (UTF-8 by default), returns a
dictionary and rejects non-object top-level JSON.

inputs requires resolved configuration. It returns named DataFrames,
registers temporary views and collects enabled audits only when metadata
is supplied. Pass audit_records as a list to retain the generated records.
Direct readers do not automatically audit.

```python
from data_engineering_core import read
```

```text
read.file(
    spark: Any,
    path: str,
    format: str,
    *,
    options: dict[str, Any] | None = None,
    **parameters: Any,
) -> Any
```
Read a file using a native Spark data format.

```text
read.csv(spark: Any, path: str, **parameters: Any) -> Any
```
Read CSV data as a Spark DataFrame.

```text
read.json(spark: Any, path: str, **parameters: Any) -> Any
```
Read JSON data as a Spark DataFrame.

```text
read.parquet(spark: Any, path: str, **parameters: Any) -> Any
```
Read Parquet data as a Spark DataFrame.

```text
read.delta(spark: Any, path: str, **parameters: Any) -> Any
```
Read Delta data as a Spark DataFrame.

```text
read.table(
    spark: Any,
    name: str,
    *,
    options: dict[str, Any] | None = None,
    **parameters: Any,
) -> Any
```
Read a catalog table as a Spark DataFrame.

```text
read.inputs(
    spark: Any,
    configuration: dict[str, Any],
    *,
    metadata: dict[str, Any] | None = None,
    audit_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]
```
Read configured inputs and register named temporary views.

```text
read.json_as_dict(
    path: str | Path,
    encoding: str = "utf-8",
) -> dict[str, Any]
```
Read a JSON file containing a top-level object.

## SQL manipulation: manipulate

See [SQL manipulation](data-manipulation.md).

spark is the provided Spark session; statement is native SQL, path is an
accessible SQL file, encoding defaults to UTF-8. Extra parameters are
passed to spark.sql. sql and sql_file return DataFrames; native SQL and
file errors propagate. steps expects resolved configuration and a
project_root directory; datasets is an optional mapping of input names to
DataFrames (copied, not mutated). Register manually supplied views
before calling steps directly. Named results are returned and registered;
unnamed results are not retained or audited. metadata and audit_records
have the same meaning as in read.inputs. Direct SQL calls do not
automatically audit.

```python
from data_engineering_core import manipulate
```

```text
manipulate.sql(
    spark: Any,
    statement: str,
    **parameters: Any,
) -> Any
```
Execute a native Spark SQL statement.

```text
manipulate.sql_file(
    spark: Any,
    path: str | Path,
    encoding: str = "utf-8",
    **parameters: Any,
) -> Any
```
Load and execute a standalone SQL file.

```text
manipulate.steps(
    spark: Any,
    configuration: dict[str, Any],
    project_root: str | Path,
    datasets: dict[str, Any] | None = None,
    *,
    metadata: dict[str, Any] | None = None,
    audit_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]
```
Execute configured SQL steps in order.

## Temporary views: view

See [Temporary views](data-manipulation.md).

dataframe is a Spark DataFrame and name is a logical temporary view name.
register returns None and uses createTempView inside a managed scope;
outside it calls createOrReplaceTempView for compatibility. Native
Spark errors propagate. scope is a context manager accepting the
Spark session and yielding None. Owned views are removed on exit;
dependent DataFrame actions must run before exit. A collision raises
native Spark errors without replacing an existing name. Nested scope
attempts raise RuntimeError; validate_session raises ValueError for a
session that is not the active scope's supplied session. The configured
read, manipulation and pipeline execution functions validate the session.
Cleanup propagates the first error on normal exit and preserves an
earlier processing exception. See [Pipeline Execution](pipeline-execution.md).

```python
from data_engineering_core import view
```

```text
view.scope(spark: Any) -> Iterator[None]
```
Manage temporary view ownership through caller consumption and cleanup.

```text
view.validate_session(spark: Any) -> None
```
Require the supplied session to match the active scope, if any.

```text
view.register(dataframe: Any, name: str) -> None
```
Register a named view using the active lifecycle policy.

## Data persistence: write

See [Data persistence](data-persistence.md).

dataframe is a Spark DataFrame, path a physical file destination, name
a physical catalog table name and format a native Spark format. mode
defaults to overwrite (destructive to existing data); table format
defaults to delta. options is the native option dictionary; extra
parameters are passed to save/saveAsTable (e.g. partitionBy).
Format-specific wrappers delegate to file. All writers return None and
native Spark errors propagate.

outputs accepts a dictionary of named DataFrames and resolved
configuration. Source lookups are case-insensitive. It requires
metadata to perform configured auditing, and can append records to an
optional audit_records list. Direct writes do not automatically audit.
Neither write failures nor post-write audit failures roll back earlier
independent writes.

```python
from data_engineering_core import write
```

```text
write.file(
    dataframe: Any,
    path: str,
    format: str,
    mode: str = "overwrite",
    *,
    options: dict[str, Any] | None = None,
    **parameters: Any,
) -> None
```
Write a DataFrame using a native Spark file format.

```text
write.csv(dataframe: Any, path: str, **parameters: Any) -> None
```
Write a DataFrame as CSV.

```text
write.json(dataframe: Any, path: str, **parameters: Any) -> None
```
Write a DataFrame as JSON.

```text
write.parquet(dataframe: Any, path: str, **parameters: Any) -> None
```
Write a DataFrame as Parquet.

```text
write.delta(dataframe: Any, path: str, **parameters: Any) -> None
```
Write a DataFrame as Delta.

```text
write.table(
    dataframe: Any,
    name: str,
    format: str = "delta",
    mode: str = "overwrite",
    *,
    options: dict[str, Any] | None = None,
    **parameters: Any,
) -> None
```
Write a DataFrame to a catalog table.

```text
write.outputs(
    datasets: dict[str, Any],
    configuration: dict[str, Any],
    *,
    metadata: dict[str, Any] | None = None,
    audit_records: list[dict[str, Any]] | None = None,
) -> None
```
Persist configured named datasets.

## Execution metadata: execution

See [Execution metadata](execution-metadata.md).

configuration is resolved configuration (or an empty dict when starting
before preparation); environment is the selected name. Batch and
correlation identifiers and optional Git commit strings match pipeline.run.
start returns mutable metadata. success and failure mutate status and
end_time in place. operation_manifest creates new runtime UUIDs in order.
Do not regenerate it after execution has begun. operation is a context
manager: operation_type is read/manipulate/write and index is zero-based
within that type; on normal exit it marks success and on Exception marks
failed, restoring the previous operation context. None metadata bypasses
tracking. persist requires completed metadata and configured execution
storage, returns the created Path and rejects running status; existing
files are not overwritten. execution_path resolves a path without writing.
Filesystem/serialization errors propagate.

```python
from data_engineering_core import execution
```

```text
execution.start(
    configuration: dict[str, Any],
    environment: str,
    *,
    batch_id: str | None = None,
    correlation_id: str | None = None,
    project_git_commit: str | None = None,
    core_git_commit: str | None = None,
) -> dict[str, Any]
```
Initialize execution metadata using resolved configuration.

```text
execution.success(metadata: dict[str, Any]) -> None
```
Record successful completion of an execution.

```text
execution.failure(metadata: dict[str, Any]) -> None
```
Record unsuccessful completion of an execution.

```text
execution.execution_path(
    config: dict[str, Any],
    metadata: dict[str, Any],
) -> Path
```
Resolve persistent execution metadata storage.

```text
execution.persist(
    config: dict[str, Any],
    metadata: dict[str, Any],
) -> Path
```
Persist completed execution metadata.

```text
execution.operation_manifest(
    configuration: dict[str, Any],
) -> list[dict[str, Any]]
```
Identify configured operations in execution order.

```text
execution.operation(
    metadata: dict[str, Any] | None,
    operation_type: str,
    index: int,
)
```
Track one configured processing operation.

## Application logging: application_logging

See [Application logging](application-logging.md).

config is effective configuration containing logging and, for
persistence, environment storage; metadata supplies execution context
and should be supplied when correlating with a tracked execution.
Omitted metadata generates a logging context with identifiers.
session is a context manager
that initializes configured logging (or buffers records if no config)
and releases owned resources; it yields the core logger. configure applies settings to an active
session and replays buffered records; it raises RuntimeError without an
active buffering session or when already configured. Prefer session
or pipeline.run.
operation_context associates the active runtime operation ID with nested
log records. instrument is a decorator factory: parameters are selected
argument names (including dot-separated dictionary keys), level is a
Python numeric logging level. It preserves the function return and
native exceptions. validate_level resolves a named Python logging level
or raises ValueError. exception_details serializes type/traceback
frames without automatically including exception contents. log_path
resolves the per-execution log path. JsonFormatter is a standard logging
Formatter subclass returning a JSON string for a LogRecord.
Setup/storage errors can propagate; instrumented log emission is
best-effort. See the logging guide for parameter redaction limitations.

```python
from data_engineering_core import application_logging
```

```text
application_logging.validate_level(level: str) -> int
```
Resolve a native Python logging level.

```text
application_logging.exception_details(error: BaseException) -> dict[str, Any]
```
Serialize native exception information without sensitive contents.

```text
application_logging.log_path(
    config: dict[str, Any],
    metadata: dict[str, Any],
) -> Path
```
Resolve an execution-specific log file location.

```text
application_logging.operation_context(operation_id: str)
```
Associate application logs with a processing operation.

```text
application_logging.session(
    config: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
)
```
Manage execution logging and release owned resources.

```text
application_logging.configure(
    config: dict[str, Any],
    metadata: dict[str, Any] | None = None,
) -> None
```
Apply effective settings and replay preparation records.

```text
application_logging.instrument(
    *,
    parameters: tuple[str, ...] = (),
    level: int = logging.INFO,
)
```
Capture operation duration and selected input parameters.

## Operational auditing: audit

See [Operational auditing](operational-auditing.md).

settings is an effective audit settings dictionary, dataframe is a Spark
DataFrame, observation is the handle returned by observe (or None).
expressions returns COUNT(*) plus configured aggregates and rejects
reserved/duplicate names. aggregate returns named metric dictionaries.
metric wraps value, method and availability. observe returns the
DataFrame and observation handle; observed_metrics is used after a write
action, not before. delta_metrics expects a physical Delta destination,
Spark session, write UUID and is_table flag; it returns history metrics
matched to that write. destination_metrics prefixes collected metrics
with destination_. create_record/record use execution metadata,
operation type, optional logical dataset and physical location, metrics
and optional write_id. record creates and optionally persists using
settings.persistent; persist requires configured storage, returns the Path
and refuses to replace an existing file. audit_path only resolves a path.
Invalid metric definitions, native Spark and persistence exceptions
propagate. Neither aggregate nor record starts an execution for you.

```python
from data_engineering_core import audit
```

```text
audit.expressions(settings: dict[str, Any]) -> dict[str, str]
```
Return default and configured aggregation expressions.

```text
audit.metric(
    value: Any,
    method: str,
    *,
    available: bool = True,
) -> dict[str, Any]
```
Represent a metric without confusing null and unavailable.

```text
audit.aggregate(
    dataframe: Any,
    settings: dict[str, Any],
) -> dict[str, Any]
```
Collect all requested metrics in one aggregation action.

```text
audit.observe(
    dataframe: Any,
    settings: dict[str, Any],
) -> tuple[Any, Any]
```
Attach a fresh observation to an audited write.

```text
audit.observed_metrics(
    observation: Any,
    dataframe: Any,
    settings: dict[str, Any],
) -> dict[str, Any]
```
Retrieve observation metrics or explicitly aggregate.

```text
audit.delta_metrics(
    spark: Any,
    destination: str,
    write_id: str,
    *,
    is_table: bool,
) -> dict[str, Any]
```
Retrieve metrics for a specifically identified Delta commit.

```text
audit.destination_metrics(
    dataframe: Any,
    settings: dict[str, Any],
) -> dict[str, Any]
```
Collect independent destination verification metrics.

```text
audit.create_record(
    metadata: dict[str, Any],
    operation: str,
    dataset: str | None,
    physical_location: str | None,
    metrics: dict[str, Any],
    *,
    write_id: str | None = None,
) -> dict[str, Any]
```
Create a versioned operational audit record.

```text
audit.audit_path(
    configuration: dict[str, Any],
    record: dict[str, Any],
) -> Path
```
Resolve persistent audit storage.

```text
audit.persist(
    configuration: dict[str, Any],
    record: dict[str, Any],
) -> Path
```
Persist one audit record without replacing existing records.

```text
audit.record(
    configuration: dict[str, Any],
    metadata: dict[str, Any],
    settings: dict[str, Any],
    operation: str,
    dataset: str | None,
    physical_location: str | None,
    metrics: dict[str, Any],
    *,
    write_id: str | None = None,
) -> dict[str, Any]
```
Create and optionally persist an operational audit record.

## Error reporting: error_reporting

See [Error reporting](error-handling.md).

metadata is the applicable execution metadata. error is the original
exception, operation is an optional diagnostic function/name,
classification defaults to technical, message is an optional safe
caller message and details is a JSON-compatible dictionary. create builds
a record; report persists it if config specifies errors storage and
returns the record. failed_operation examines the exception traceback.
error_path resolves a path; persist creates the file and returns Path,
failing on existing files or serialization/storage errors. report_failure
is the pipeline's best-effort reporting helper, suppressing secondary
reporting exceptions. Initialization failure incidents created by the
pipeline have a null execution_id and use uninitialized_<error_id>.json;
normal records retain the existing execution-prefixed filename.
Explicit messages/details must not disclose secrets.

```python
from data_engineering_core import error_reporting
```

```text
error_reporting.failed_operation(error: BaseException) -> str | None
```
Identify the deepest core operation in an exception traceback.

```text
error_reporting.create(
    metadata: dict[str, Any],
    *,
    error: BaseException | None = None,
    operation: str | None = None,
    classification: str = "technical",
    message: str | None = None,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]
```
Create a structured error record.

```text
error_reporting.error_path(
    config: dict[str, Any],
    record: dict[str, Any],
) -> Path
```
Resolve the configured error record destination.

```text
error_reporting.persist(
    config: dict[str, Any],
    record: dict[str, Any],
) -> Path
```
Persist a structured error record as JSON.

```text
error_reporting.report(
    config: dict[str, Any],
    metadata: dict[str, Any],
    *,
    error: BaseException | None = None,
    operation: str | None = None,
    classification: str = "technical",
    message: str | None = None,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]
```
Create and optionally persist a structured error record.

```text
error_reporting.report_failure(
    config: dict[str, Any],
    metadata: dict[str, Any],
    error: BaseException,
) -> None
```
Report an execution failure without replacing its exception.

## Source provenance: provenance

See [Source provenance](source-provenance.md).

checksum reads actual accessible path bytes with a supported fixed-length
hashlib algorithm (SHA-256 by default), returns algorithm and hex value.
utc_timestamp returns the current UTC ISO string. create_record takes a
required nonempty source_name, optional source_location/version,
original_filename, source_references, timezone-aware acquisition_timestamp,
acquisition_method, file_path, checksum_algorithm and existing metadata.
Unknown optional values remain null. record accepts the same record
parameters via keyword arguments; configuration is required only when
persistent=True. provenance_path resolves a path; persist requires
configured provenance storage and returns an exclusive-created Path.
Invalid inputs, checksums and persistence errors propagate. No Spark,
source copying or automatic ingestion is involved.

```python
from data_engineering_core import provenance
```

```text
provenance.utc_timestamp() -> str
```
Return the current UTC timestamp.

```text
provenance.checksum(
    path: str | Path,
    algorithm: str = "sha256",
) -> dict[str, str]
```
Calculate a checksum from actual file contents.

```text
provenance.create_record(
    *,
    source_name: str,
    source_location: str | None = None,
    source_version: str | None = None,
    original_filename: str | None = None,
    source_references: list[str] | None = None,
    acquisition_timestamp: str | datetime | None = None,
    acquisition_method: str | None = None,
    file_path: str | Path | None = None,
    checksum_algorithm: str = "sha256",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]
```
Construct a versioned source provenance record.

```text
provenance.provenance_path(
    configuration: dict[str, Any],
    record: dict[str, Any],
) -> Path
```
Resolve persistent provenance storage.

```text
provenance.persist(
    configuration: dict[str, Any],
    record: dict[str, Any],
) -> Path
```
Persist provenance without replacing an existing record.

```text
provenance.record(
    configuration: dict[str, Any] | None = None,
    *,
    persistent: bool = False,
    **parameters: Any,
) -> dict[str, Any]
```
Create and optionally persist source provenance.

## Examples

[Getting Started](getting-started.md) demonstrates complete and independent
processing. [Operational Auditing](operational-auditing.md),
[Source Provenance](source-provenance.md), [Application Logging](application-logging.md)
and [Error Handling](error-handling.md) cover independent operational calls.
