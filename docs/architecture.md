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
| execution | Execution identification, timestamps and status |
| read | Data access |
| view | Temporary view registration |
| manipulate | SQL execution and transformation |
| write | Data persistence |
| pipeline | Configuration preparation and processing coordination |

## Processing Architecture

    Project Configuration
    Environment Configuration
    Pipeline Configuration
              |
              v
    Configuration Resolution
              |
              v
    Execution Initialization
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
    Execution Completion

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

Additional configuration loaders: TBD.

## Operational Architecture

### Application Logging

Implemented using the Python standard logging library with
structured JSON Lines records, configurable hierarchical levels,
console output and persistent storage.

Reusable instrumentation captures successful and failed operation
durations and optionally captures explicitly selected input parameters.

Pipeline logging includes preparation records, execution identifiers
and correlation identifiers.

Execution-specific routing isolates cooperating Python execution
contexts without requiring additional Spark actions.

Persistent logging and SQL access have been verified in Databricks
using Unity Catalog volumes.

See [Application Logging](application-logging.md).

### Error Reporting

Implemented through reusable structured error reporting with
a versioned JSON contract, unique incident identifiers,
execution metadata and native exception stack frames.

Pipeline failures generate structured error records when
error storage is configured.

Secondary reporting failures do not replace original
processing exceptions.

Error persistence and SQL access have been verified on
Databricks using Unity Catalog volumes.

See [Error Handling](error-handling.md).

### Operational Auditing - TBD

Record counts and configurable SQL metrics.

Native Spark and Delta metrics shall be preferred
where appropriate.

Audit collection and persistence shall be configurable.

### Source Provenance - TBD

Source identification, acquisition metadata,
checksums and provenance recording.

Source acquisition and preservation remain independent
of ordinary pipeline processing.

### Execution Metadata

Execution identification, correlation identifiers,
timestamps and execution status are implemented.

Persistent execution metadata reporting: TBD.

Failure metadata reporting: TBD.

## Additional Planned Capabilities

- Temporary dataset isolation and cleanup: TBD.
- Configurable schema protection: TBD.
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

- [Architectural Decisions](decisions.md)
- [Development Roadmap](todo-list.md)
- [Project Configuration](project-configuration.md)
- [Environment Configuration](environment.md)
- [Pipeline Configuration](pipeline-configuration.md)
- [Configuration Precedence](configuration-precedence.md)
- [Pipeline Execution](pipeline-execution.md)
- [Execution Metadata](execution-metadata.md)
- [Data Access](data-access.md)
- [Data Manipulation](data-manipulation.md)
- [Data Persistence](data-persistence.md)
