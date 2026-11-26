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
