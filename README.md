# Data Engineering Core

Reusable data engineering functionality for independent
domain projects.

## Getting Started

New developers should begin with the
[Getting Started Guide](docs/getting-started.md).

The guide covers local installation, automated testing,
Databricks installation, project configuration and
pipeline execution.

## Objectives

- Provide reusable data engineering capabilities.
- Support configuration-driven processing.
- Favor SQL-first processing and native Spark functionality.
- Maintain professionally relevant engineering practices.
- Support cloud portability where practical.
- Allow consuming projects to define processing policies.

## Initial Platform

- Python
- PySpark
- Spark SQL
- Databricks
- Delta Lake
- Unity Catalog

## Current Capabilities

- Configuration loading, resolution and validation.
- Environment selection.
- File and catalog table access.
- SQL manipulation.
- Data persistence.
- Pipeline coordination.
- Execution identification and status tracking.

## Documentation

- [Getting Started](docs/getting-started.md)
- [Architecture](docs/architecture.md)
- [Architectural Decisions](docs/decisions.md)
- [Development Roadmap](docs/todo-list.md)
- [Certification](docs/certification.md)

## Development Status

Available for initial developer use.

Configuration-driven data access, SQL manipulation and
persistence have been demonstrated in Databricks.

The framework remains under active development.

Planned capabilities include:

- Application logging.
- Structured error reporting.
- Operational auditing.
- Source provenance.
- Persistent execution metadata.
- Temporary dataset lifecycle management.

Outstanding architectural capabilities are identified
as TBD in the architecture documentation.

The development roadmap tracks implementation and
verification requirements.
