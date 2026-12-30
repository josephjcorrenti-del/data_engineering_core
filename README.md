# Data Engineering Core

Reusable data engineering functionality for independent
domain projects.

## Getting Started

Data engineers consuming core should begin with the
[Getting Started Guide](docs/getting-started.md) and
[User Guide](docs/user-guide.md). Contributors should use
[Developer Setup and Distribution](docs/developer-setup.md).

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
- Pipeline coordination and explicit managed temporary view scopes.
- Batch, execution and operation identification, optional correlation
  identifiers and execution lifecycle tracking.
- Structured Python application logging.
- Configurable operational auditing, including counts and control totals.
- Structured error reporting and configured execution metadata persistence.
- Independent source provenance and checksums.

## Documentation

### Users

- [Getting Started](docs/getting-started.md)
- [User Guide](docs/user-guide.md)
- [Configuration Reference](docs/configuration-reference.md)
- [Python API Reference](docs/python-api.md)
- [Databricks Usage](docs/databricks.md)
- [Operational Auditing](docs/operational-auditing.md)
- [Source Provenance](docs/source-provenance.md)
- [Troubleshooting](docs/troubleshooting.md)

### Contributors

- [Developer Setup and Distribution](docs/developer-setup.md)
- [Source Templates](docs/source-templates.md)

### Architecture and Governance

- [Architecture](docs/architecture.md)
- [Architectural Decisions](docs/decisions.md)
- [Development Roadmap](docs/todo-list.md)
- [Certification](docs/certification.md)

## Development Status

Phase 1 minimum viable core implementation and verification are
complete. Real-source Bronze ingestion remains tracked in the
consuming research project.

Configuration-driven data access, SQL manipulation, Delta persistence
and operational record correlation have been demonstrated in Databricks
using synthetic integration data. On 28-Dec-2026, core commit 180f116
passed 607 unit and 16 local Spark integration tests; platform
verification included successful and failed pipeline executions and
SQL access to operational records.

On 29-Dec-2026, 632 unit tests and 20 local Spark integration tests
passed, plus three subtests, after the initialization failure reporting
implementation. The Getting Started tutorial also passed in Databricks
using a separate synthetic consuming project.

On 29-Dec-2026, a wheel from commit aa8d0c5 (0.1.0) was built,
installed into a clean virtual environment and import/dependency
verified. See [Developer Setup and Distribution](docs/developer-setup.md).

The framework remains under active development.

Planned capabilities include:

- Expanded data quality, processing and audit capabilities.
- Outstanding integration and onboarding requirements.

Outstanding architectural capabilities are identified
as TBD in the architecture documentation.

The development roadmap tracks implementation and
verification requirements.
