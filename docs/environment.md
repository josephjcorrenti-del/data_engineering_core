# Environment Configuration

## Purpose

Environment configuration determines where pipeline processing occurs,
independently of what processing the pipeline performs.

The consuming project owns its environment names and configuration values.
The core provides reusable environment selection and configuration resolution.

## Configuration Organization

The recommended consuming project structure is:

    config/
        environments/
            dev.json
            prod.json
        pipelines/

Environment names are derived from JSON configuration filenames.

The core does not require specific environment names.

## Environment Configuration Schema

```json
{
    "catalog": "sandbox",
    "storage_root": "/Volumes/sandbox",
    "operations": {
        "logs": "operations/logs",
        "audits": "operations/audits",
        "errors": "operations/errors",
        "executions": "operations/executions",
        "provenance": "operations/provenance",
        "quality": "operations/quality"
    }
}
```

The values above are illustrative environment settings,
not mandatory core defaults.

### Environment Properties

| Property | Type | Required |
| --- | --- | --- |
| catalog | String | Yes |
| storage_root | String | Yes |
| operations | Object | Conditional |
| defaults | Object | No |
| logging | Object | No |
| audit | Object | No |

- Environment identification is derived from the selected
  configuration filename.
- Environment-specific processing, logging and auditing
  overrides are supported.
- Credentials shall not be stored in environment
  configuration.

### Operational Storage

| Property | Purpose |
| --- | --- |
| logs | Persistent application logs |
| audits | Persistent audit records |
| errors | Structured error records |
| executions | Execution metadata |
| provenance | Source provenance records |
| quality | Data quality records |

- Operational storage locations are relative to the
  configured storage root.
- Locations are required when their corresponding
  persistent functionality is used. Configuring operations.executions
  enables completed execution metadata persistence; operations.errors
  enables structured pipeline error persistence when storage can be
  resolved. Persistent logging and auditing also require their respective
  configuration flags. Provenance requires an explicit persistence request;
  a storage location alone does not create provenance records. See
  [Source Provenance](source-provenance.md).
- The quality location reserves storage for planned data quality
  reporting; configuring it does not implement data quality checks.
- Environment-specific storage roots provide physical
  separation between environments.
- The core manages operational record formats, filename
  generation and location resolution.
- The consuming project owns physical storage and
  retention policies.

### Location Resolution

Given the example environment configuration:

| Logical Location | Resolved Location |
| --- | --- |
| silver.measurements | sandbox.silver.measurements |
| bronze/source_files | /Volumes/sandbox/bronze/source_files |
| operations/logs | /Volumes/sandbox/operations/logs |

- Table locations are resolved against the catalog.
- Remote file locations are resolved against the
  storage root.
- Remote storage resolution remains independent of
  local filesystem path resolution.
- Configuration shall not silently redirect processing
  to another environment.
- Unity Catalog is the initial implementation.
- Reusable processing logic shall not hardcode
  Unity Catalog storage paths.

### Environment Overrides

Environment configuration may override project-level
processing defaults, logging and auditing settings.

The configuration structures defined in
project-configuration.md and pipeline-configuration.md
shall be reused.

### Implementation Scope

This section defines the environment configuration
contract.

JSON loading, content validation, configuration
precedence and remote location resolution remain
separate implementation responsibilities.

## Public Interfaces

### resolve_environment

    resolve_environment(environment, available_environments) -> str

Validates an explicitly selected environment against a collection
of available environment names.

- Environment names are case-sensitive.
- Missing, empty and whitespace-only selections are rejected.
- Unknown environments are rejected.
- No environment is selected automatically.
- Invalid selections raise ValueError.

### resolve_environment_config

    resolve_environment_config(environment, config_directory) -> Path

Discovers available JSON configuration files within the supplied
directory and resolves the selected environment configuration.

- Returns an absolute pathlib.Path.
- Rejects missing or unknown environment selections.
- Raises FileNotFoundError if the configuration directory does not exist.
- Ignores non-JSON files and directories.
- Excludes symbolic links resolving outside the configuration directory.
- Does not read, parse or validate JSON contents.

## Usage

    from data_engineering_core.environment import (
        resolve_environment_config,
    )

    config_path = resolve_environment_config(
        "dev",
        "config/environments",
    )

The configuration directory is supplied by the consuming application.
Relative directory paths are resolved against the current working directory.

## Responsibility Boundaries

The core owns:

- Environment selection.
- Configuration file discovery.
- Configuration path resolution.

The consuming project owns:

- Environment names.
- Configuration directory locations.
- Environment-specific configuration values.
- Explicit environment selection at execution time.

JSON loading and content validation are separate core responsibilities.

## Governing Decisions

- Decision 005 - Core and domain project separation.
- Decision 008 - Engineering quality.
- Decision 013 - Automated testing standards.
- Decision 014 - Environment configuration.
