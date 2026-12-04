# Architectural Decisions

## 001 - Project Purpose

The data_engineering_core project provides reusable data
engineering functionality across independent domain projects.

Core responsibilities include:

- Reading data.
- Writing data.
- Modifying persisted data.
- Environment management.
- Configuration loading.
- Generic data validation.
- Operational logging and auditing.

The core shall not contain domain-specific business logic.

## 002 - Technology-Independent Naming

Repository and package names shall describe functional
responsibilities rather than technologies or vendors.

Platform-specific implementations shall reside below
the core package boundary.

Additional platform abstractions shall not be introduced
without a demonstrated requirement.

## 003 - Execution Platform

Databricks is the initial supported execution platform.

Python, PySpark and SQL are the primary implementation
languages and processing interfaces.

Delta Lake is the primary structured storage format.

Unity Catalog is the primary catalog and governance system.

## 004 - Cloud Portability

The project shall remain cloud-agnostic where practical.

Cloud-specific storage paths, credentials and infrastructure
configuration shall not be hardcoded into reusable logic.

Supporting additional execution platforms is not an
immediate requirement.

## 005 - Repository Boundaries

The core shall not depend on any consuming domain project.

Domain projects shall consume the core through defined
and documented interfaces.

Project-specific schemas, business keys, transformations
and configuration values belong to the domain project.

## 006 - Development and Version Control

Git is the source of truth for code and documentation.

Local development shall use isolated Python environments.

Python packaging shall use pyproject.toml.

Reusable functionality shall reside in importable modules
rather than being implemented exclusively in notebooks.

Databricks shall provide the primary execution and
integration testing environment.

## 007 - Professional Relevance

Technology selection shall favor mature, actively supported
and professionally relevant tools and practices.

Cutting-edge technology is not a project requirement.

Experimental features shall require a demonstrated need
and an explicit architectural decision.

Professional standards shall be applied proportionately
to the size and complexity of the project.

## 008 - Engineering Quality

Implementation shall prioritize:

- Maintainability.
- Reliability.
- Testability.
- Reproducibility.
- Idempotency.
- Data quality.
- Traceability.
- Security.
- Cost awareness.

Credentials shall never be committed to source control.

## 009 - Certification Alignment

The project shall provide practical experience relevant
to Databricks Data Engineer certifications.

Certification objectives may inform implementation
decisions but shall not override project requirements.

Obtaining certification is optional.

## 010 - Development Governance

The TODO list defines the development roadmap.

Architectural decisions govern implementation.

Changes shall be small, inspectable and independently
testable where practical.

New dependencies, architectural boundaries and major
design changes shall be discussed before implementation.

Reusable functionality shall be developed incrementally
in response to demonstrated requirements.

A TODO item shall not be marked complete until its
acceptance requirements have been satisfied.

## 011 - Logging and Operational Auditing

Application logging, operational auditing and platform monitoring shall be treated as distinct responsibilities.

Application logging shall use the Python standard logging library and support human-readable and structured output.

Reusable modules shall use named loggers and shall not automatically configure the root logger.

Logging configuration shall be controlled by the consuming application's entry point.

Pipeline execution shall support correlation identifiers that associate related operations with a common execution.

Operational auditing shall use structured, persistent and queryable records where required.

Operational metadata shall remain logically separate from domain data.

Logging and auditing shall not expose credentials, secrets or sensitive record contents.

Logging shall not introduce unnecessary data processing or materially increase processing costs.

Native platform monitoring capabilities shall be utilized where appropriate.

Logging and auditing functionality shall be developed incrementally in response to actual operational requirements.
Application logging shall always be available.

Persistent operational auditing shall be configurable
by the consuming project.

The core shall provide auditing mechanisms without
requiring persistent audit records for every operation.

## 012 - SQL-First Data Processing

Spark SQL shall be the preferred interface for reading, writing, transforming and modifying data.

Reading, manipulation and writing shall be separate logical responsibilities.

Domain-specific transformation SQL shall reside in standalone SQL files under source control.

JSON configuration shall define named input locations, ordered manipulation steps and named output locations.

Manipulation steps shall reference logical datasets rather than physical storage locations.

Each manipulation step may expose a named intermediate dataset for use by subsequent steps.

Manipulation shall not require intermediate data persistence.

Persistence shall be controlled independently of transformation logic.

The core shall provide reusable mechanisms for configuration loading, validation, data access, SQL execution, persistence, logging and optional operational auditing.

Multiple inputs, manipulation steps and outputs shall be supported by the configuration model.

Python and the DataFrame API may be used where SQL is insufficient or where programmatic operations provide a demonstrated advantage.

Unnecessary intermediate computation and persistence shall be avoided.

The exact configuration schema and execution interfaces shall be established through practical validation before implementation.

## 013 - Automated Testing Standards

Automated tests shall be developed alongside implementation.

Tests shall verify public interfaces, expected behavior, failure conditions and relevant edge cases.

Related tests shall be logically grouped by the functionality being tested.

Test cases shall favor explicit, descriptive names and readability over minimizing source code length.

Duplicated test setup shall be reduced through reusable fixtures or helper functions where doing so improves maintainability.

Distinct test scenarios shall not be removed solely because they exercise similar implementation paths.

Public interfaces shall be tested independently of their internal implementation relationships.

Parameterized tests may be used where they improve readability without obscuring the behavior being verified.

Tests shall remain independently executable and shall not unnecessarily depend on execution order or shared mutable state.

External infrastructure shall not be required for unit tests unless the functionality being tested specifically requires integration with that infrastructure.

Test execution performance shall be optimized in response to demonstrated requirements rather than speculative concerns.

Existing automated tests shall pass before implementation changes are considered complete.

## 014 - Environment Configuration

Environment configuration shall be logically separate from pipeline configuration.

Environment configuration shall determine where processing occurs.

Pipeline configuration shall determine what processing occurs.

Execution environments shall be explicitly selected by the consuming application.

The core shall not automatically select a production environment.

Missing or unknown environment selections shall be rejected.

Environment names and project-specific configuration values shall be defined by the consuming project.

The core shall provide reusable mechanisms for environment selection and configuration resolution.

JSON shall be the initial configuration format.

Configuration files shall be resolved within explicitly designated configuration directories.

Configuration resolution shall not permit access to files outside the designated configuration directory.

Environment-specific infrastructure values shall not be hardcoded into reusable processing logic.

Credentials and secrets shall not be stored in source-controlled configuration files.

Environment configuration shall be developed incrementally in response to demonstrated requirements.
