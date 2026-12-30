# Project Configuration

## Purpose

Project configuration establishes project identification,
directory organization and shared processing defaults.

Project configuration remains independent of individual
pipelines and environment-specific infrastructure.

## Project Structure

```json
{
    "name": "pigeon_research",
    "description": "Historical and modern pigeon research.",
    "directories": {
        "environments": "config/environments",
        "pipelines": "config/pipelines",
        "sql": "sql"
    },
    "defaults": {
        "read": {
            "formats": {
                "csv": {
                    "options": {
                        "encoding": "UTF-8",
                        "delimiter": ",",
                        "inferSchema": false,
                        "mode": "FAILFAST"
                    }
                }
            }
        },
        "write": {
            "mode": "overwrite"
        }
    },
    "logging": {
        "level": "INFO",
        "console": true,
        "persistent": true,
        "levels": {
            "silver.staging": "DEBUG",
            "gold.wh": "WARNING"
        }
    },
    "audit": {
        "enabled": true,
        "persistent": true,
        "verify_destination": false
    }
}
```

The values above are illustrative project settings,
not mandatory core defaults.

## Project Properties

| Property | Type | Required |
| --- | --- | --- |
| name | String | Yes |
| description | String | No |
| directories | Object | Yes |
| defaults | Object | No |
| logging | Object | No |
| audit | Object | No |

## Directory Configuration

| Property | Purpose | Required |
| --- | --- | --- |
| environments | Environment configuration directory | Yes |
| pipelines | Pipeline configuration directory | Yes |
| sql | SQL source directory | When SQL manipulation is used |

- Directory locations are relative to the project root.
- Preparation rejects project configuration or configured directories
  resolving outside the project root, including through symbolic links.
  Pipeline configuration must remain inside the selected pipeline
  directory; configured SQL files must remain inside the project root.
- The project defines its directory organization.
- The core shall not impose a medallion directory structure.
- Directory organization remains independent of physical
  data storage organization.

## Logical Namespaces

Pipeline names may use hierarchical, dot-separated
logical namespaces.

Examples:

- bronze.ingestion.measurements
- silver.staging.measurements
- silver.standardization.measurements
- gold.wh.fact_measurements
- gold.wh.dim_breed
- gold.reporting.breed_statistics

- Namespace organization is defined by the project.
- Namespaces are independent of physical catalog, schema
  and table names.
- Pipeline namespaces are included in associated
  operational records.

## Processing Defaults

- Project defaults establish shared processing behavior.
- General and format-specific defaults are supported.
- Native Spark parameters and options are preferred.
- Higher-priority configuration may override project
  defaults.
- Unconfigured native parameters retain Spark behavior.

See [Configuration Reference](configuration-reference.md) and
[Pipeline Configuration](pipeline-configuration.md) for the shared
processing configuration contract.

## Logging Configuration

| Property | Default |
| --- | --- |
| level | INFO |
| console | true |
| persistent | false |
| capture_parameters | false |
| levels | No namespace overrides |

- Project logging configuration establishes shared
  logging behavior.
- Namespace-specific levels may override the general
  logging level.
- Namespace-specific filtering within a pipeline logging session is
  handled by the execution logging router.
- Structured JSON remains the standard logging format.
- Physical log storage locations are supplied through
  environment configuration.

## Audit Configuration

| Property | Default |
| --- | --- |
| enabled | true |
| persistent | false |
| verify_destination | false |
| metrics | No additional metrics |

- Project audit configuration establishes shared
  auditing behavior.
- Record counts are collected automatically when
  auditing is enabled.
- Additional metrics use native SQL expressions.
- Pipeline, operation and execution configuration
  may override applicable audit settings.
- Physical audit storage locations are supplied through
  environment configuration.

## Environment Independence

Project configuration shall not define environment-specific
catalogs, storage roots or physical operational storage
locations.

Credentials shall not be stored in project configuration.

## Implementation Scope

This document defines the initial project configuration
contract.

Configuration loading, validation and precedence
resolution remain separate implementation responsibilities.

## Governing Decisions

- Decision 005 - Core and Project Boundaries.
- Decision 011 - Logging and Operational Auditing.
- Decision 014 - Environment Configuration.
- Decision 015 - Native Spark Integration.
- Decision 016 - Audit Collection and Performance.
- Decision 018 - Pipeline Configuration Contract.
- Decision 019 - Pipeline Identification and Execution Metadata.
