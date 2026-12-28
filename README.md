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
- Batch, execution and operation identification, optional correlation
  identifiers and execution lifecycle tracking.
- Structured Python application logging.
- Configurable operational auditing, including counts and control totals.
- Structured error reporting and configured execution metadata persistence.
- Independent source provenance and checksums.

## Documentation

- [Getting Started](docs/getting-started.md)
- [Architecture](docs/architecture.md)
- [Architectural Decisions](docs/decisions.md)
- [Development Roadmap](docs/todo-list.md)
- [Certification](docs/certification.md)

## Development Status

Available for initial developer use.

Configuration-driven data access, SQL manipulation, Delta persistence
and operational record correlation have been demonstrated in Databricks
using synthetic integration data. On 28-Dec-2026, core commit 180f116
passed 607 unit and 16 local Spark integration tests; platform
verification included successful and failed pipeline executions and
SQL access to operational records.

The framework remains under active development.

Planned capabilities include:

- Temporary dataset lifecycle management.
- Expanded data quality, processing and audit capabilities.
- Outstanding integration, cross-platform and onboarding requirements.

Outstanding architectural capabilities are identified
as TBD in the architecture documentation.

The development roadmap tracks implementation and
verification requirements.
