# Data Engineering Core - Architecture

## Purpose

Provide reusable data engineering capabilities for
independent domain projects.

The core provides mechanisms. Consuming projects determine
processing requirements, configuration and applicable policies.

## Development Status

The framework is under active development and available
for initial developer use.

Configuration-driven data access, SQL manipulation and
persistence have been demonstrated in Databricks.

TBD identifies planned architectural capabilities that
have not yet been implemented.

## Dependency Direction

    Domain Project
         |
         v
    Data Engineering Core
         |
         v
    Processing and Storage Platform

The core must not depend on its consumers.

## Technology Stack

- Python
- PySpark
- Spark SQL
- Databricks
- Delta Lake
- Unity Catalog
- pytest
- Git

Databricks is the initial supported execution platform.

Generic Spark processing remains separate from
platform-specific integration.

## Implemented Components

| Module | Responsibility |
| --- | --- |
| configuration | Configuration loading, resolution and validation |
| environment | Execution environment selection |
| location | Data location resolution |
| execution | Batch/execution/operation identification, status and persistence |
| application_logging | Structured Python logging and instrumentation |
| audit | Configurable operational metrics and audit persistence |
| error_reporting | Structured error record creation and persistence |
| provenance | Source identification, checksums and provenance persistence |
| read | Data access |
| view | Temporary view registration and explicit managed cleanup |
| manipulate | SQL execution and transformation |
| write | Data persistence |
| pipeline | Configuration preparation and processing coordination |

## Processing Architecture

    Execution Initialization
              |
              v
    Project / Environment / Pipeline Configuration
    Configuration Resolution
              |
              v
    Operation Manifest and Logging Context
              |
              v
            Read
              |
              v
          Manipulate
              |
              v
            Write
              |
              v
    Execution Completion and Configured Metadata Persistence

Operational logging, auditing and error reporting share applicable
execution context. On failure, subsequent operations are not attempted.

Read, manipulate and write are independently executable
processing stages.

Individual stages are optional.

Spark DataFrames provide the standard dataset representation.
Named datasets are represented using Python dictionaries.

SQL is the preferred transformation language.
Native Spark and Python functionality remain available.

## Configuration Architecture

Configuration is logically separated into:

- Project configuration: common settings and defaults.
- Environment configuration: physical processing locations.
- Pipeline configuration: processing requirements.

JSON is the initial supported serialization format.

Configuration processing uses Python dictionaries and
remains independent of serialization format.

Configuration-driven local paths remain within their designated
directories after path resolution. Project configuration, configured
directories and SQL files remain within the project root; pipeline
configuration remains within its configured pipeline directory.
Independent JSON and SQL file readers retain their native caller-
supplied path behavior. Remote storage paths remain a separate
responsibility. See Decision 014.

Additional configuration loaders: TBD.

## Operational Architecture

### Application Logging

Implemented using the Python standard logging library with
structured JSON Lines records, configurable hierarchical levels,
console output and persistent storage.

Reusable instrumentation captures successful and failed operation
durations and optionally captures explicitly selected input parameters.

Pipeline logging includes preparation records and applicable batch,
execution, correlation and runtime operation identifiers.

Execution-specific routing isolates cooperating Python execution
contexts without requiring additional Spark actions.

Persistent logging and SQL access have been verified in Databricks
using Unity Catalog volumes.

See [Application Logging](application-logging.md).

### Error Reporting

Implemented through reusable structured error reporting with
a versioned JSON contract, unique incident identifiers,
execution metadata and native exception stack frames.

Pipeline failures generate structured error records when error storage
is configured and can be resolved. Configuration preparation failures
can be recorded before a logical pipeline or operation is available.
If execution initialization itself fails, core attempts to resolve the
validated environment error location and persists an independent incident
with unavailable execution metadata set to null. Databricks verification
of this initialization failure path passed on 29-Dec-2026.

Secondary reporting failures do not replace original
processing exceptions.

Error persistence and SQL access have been verified on
Databricks using Unity Catalog volumes.

See [Error Handling](error-handling.md).

### Operational Auditing

Operational auditing is implemented in the reusable audit module
and integrated into configured read, manipulation and write operations.

Auditing is enabled by default. Collection, persistence, aggregation
metrics and destination verification are configurable through project,
environment, pipeline, operation and execution settings.

Metric collection uses:

- Explicit Spark aggregation for reads and named manipulation results.
- Spark Observation during supported write operations.
- Explicit aggregation when Observation does not support the requested
  expressions or the write may be skipped in ignore mode.
- Delta transaction history for committed write metrics.
- Independent aggregation for optional destination verification.

Record counts are collected automatically. Additional metrics use
native Spark SQL aggregation expressions.

Attempted write metrics, committed write metrics and destination
metrics remain distinct. Unavailable metrics are distinguished from
available null and zero values.

Delta writes use unique write identifiers to correlate audit records
with specific transactions. Caller-supplied userMetadata is preserved
within a JSON metadata envelope.

Audit records use a versioned JSON schema containing audit identifiers,
UTC timestamps, applicable batch, execution, correlation and operation
identifiers, operation type, dataset, physical location and collected
metrics.

Persistent audit records are stored individually under the configured
environment audit location, partitioned by UTC date.

Pipeline executions return collected audit records independently of
whether persistent auditing is enabled.

Audit failures propagate to the caller. A successful data write is
not automatically repeated or rolled back following an audit failure.

Operational audit records are accessible through SQL and provide a
foundation for project-owned operational monitoring and reporting.

The implementation is verified through automated unit tests,
optional local Spark integration tests and Databricks integration
using managed Delta tables and Unity Catalog volumes.

Explicit aggregation and destination verification are separate Spark
actions and do not guarantee a shared transactional snapshot.

### Source Provenance

Source provenance is implemented in the reusable provenance module
and remains independent of ordinary pipeline processing.

The versioned JSON contract includes:

- Unique provenance identifiers.
- UTC provenance creation timestamps.
- Source identification, location, version, original filename
  and references.
- Acquisition timestamps and methods.
- Preserved file locations and checksums.
- Optional project, environment, pipeline, batch, execution,
  correlation and operation identifiers.

Creation timestamps identify when provenance records are created.
Acquisition timestamps identify when source data was acquired.
Unavailable acquisition information remains null.

Checksums are calculated incrementally from actual file contents.
SHA-256 is the default algorithm, with other supported fixed-length
algorithms available through explicit selection.

Provenance recording does not require Spark or pipeline execution.

Persistence is explicitly controlled by the caller and disabled
by default. Persistent records are stored individually under the
configured environment provenance location, partitioned by UTC
creation date.

Existing provenance records are not overwritten.
Checksum and persistence failures propagate to the caller.

Source acquisition, preservation and retention remain project
responsibilities.

The implementation is verified through automated unit tests
and Databricks integration using Unity Catalog volumes.
Persistent provenance records are accessible through SQL.

### Execution Metadata

Execution metadata identifies batches, individual executions and
configured processing operations using runtime identifiers. Optional
caller-defined correlation identifiers are independent of those IDs.
Logical operation names, order and status are recorded in an operation
manifest.

Completed execution metadata is persisted as versioned JSON when
execution storage is configured and can be resolved. Metadata is
initialized before preparation, supporting failure reporting when the
applicable storage configuration has been resolved.

Databricks integration on 28-Dec-2026 verified a shared batch with two
executions and five successful operations, matched audit records,
persisted logs, and preparation and processing failure records. SQL
access to these operational records was verified. Operational reporting
models and retention policies remain consuming-project responsibilities.

See [Execution Metadata](execution-metadata.md).

## Phase 1 Reconciliation

The minimum viable core is evaluated against the governing decisions
and the Phase 1 roadmap, not against every planned future capability.

- Decisions 001-010 and 024: reusable domain-independent package,
  repository separation, development governance and user documentation.
- Decisions 011, 016, 019, 021 and 022: operational logging, auditing,
  metadata, failure incidents and source provenance have local and
  Databricks verification.
- Decisions 012, 015, 018, 023 and 025: configured Spark reads, SQL
  manipulation, Delta persistence and coordinated or independent
  processing have local and Databricks verification.
- Decisions 013 and 017: automated testing and cross-platform CI
  established. Current-revision verification remains a release gate.
- Decision 014: explicit environment selection and configuration
  precedence are verified. Review identified missing local path
  containment during pipeline preparation. The gap has been
  corrected and verified on 29-Dec-2026 through 647 unit tests,
  20 local Spark integration tests and Databricks verification.
- Decision 020: generic data quality rule execution and reporting
  remain Phase 2 requirements. Project-defined data quality,
  retention, operational reporting and domain architecture belong
  to consuming projects.

Managed temporary view cleanup is implemented through an explicit
consuming scope, verified in local Spark and Databricks on 29-Dec-2026.
Full shared-session concurrency isolation is not provided. Native
schema enforcement is the initial destination protection mechanism.
The Phase 2 roadmap retains expanded auditing, including precision,
write-mode and performance checks, no-op Observation behavior and CSV
destination verification. The backlog retains additional platform,
native Spark and persisted-data-modification requirements.

The independent tutorial passed on 29-Dec-2026. Core Phase 1
implementation and verification are complete. Real-source Bronze
ingestion acceptance remains a consuming-project responsibility
and is tracked under pigeon_research Phase 1.

## Additional Planned Capabilities

- Expanded destination schema protection policies: TBD. Initial Delta
  schema protection is implemented through native enforcement.
- Explicit cross-environment access: TBD.
- Expanded native Spark method support: TBD.
- Data quality mechanisms: TBD.
- Persisted data modification operations: TBD.
- Additional platform integration: TBD.

## Repository Responsibilities

The core owns reusable processing capabilities,
configuration contracts and operational mechanisms.

Consuming projects own:

- Domain-specific processing.
- Data architecture and modeling.
- Processing configuration.
- Physical storage organization.
- Applicable processing policies.
- Source acquisition and preservation.
- Reporting and visualization.

## Related Documentation

- [User Guide](user-guide.md)
- [Python API Reference](python-api.md)
- [Developer Setup and Distribution](developer-setup.md)

- [Architectural Decisions](decisions.md)
- [Development Roadmap](todo-list.md)
- [Project Configuration](project-configuration.md)
- [Environment Configuration](environment.md)
- [Pipeline Configuration](pipeline-configuration.md)
- [Configuration Precedence](configuration-precedence.md)
- [Pipeline Execution](pipeline-execution.md)
- [Execution Metadata](execution-metadata.md)
- [Application Logging](application-logging.md)
- [Error Handling](error-handling.md)
- [Data Access](data-access.md)
- [Data Manipulation](data-manipulation.md)
- [Data Persistence](data-persistence.md)
