# Data Engineering Core - Architecture

## Purpose

Provide reusable data engineering functionality for
independent domain projects.

## Dependency Direction

Domain Project
    |
    v
Data Engineering Core
    |
    v
Processing and Storage Platform

The core must not depend on its consumers.

## Initial Technology Stack

- Python
- PySpark
- SQL
- Databricks
- Delta Lake
- Unity Catalog
- pytest
- Git

## Logical Responsibilities

### Readers

Read data from supported sources.

### Writers

Persist data to supported destinations.

### Modifiers

Modify existing persisted data.

### Environment

Resolve execution environment and configuration.

## Implementation Status

Repository structure established.

Functional interfaces and implementations have not
yet been defined.
