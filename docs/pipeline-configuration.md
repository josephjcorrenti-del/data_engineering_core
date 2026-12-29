# Pipeline Configuration

## Purpose

Pipeline configuration defines what processing occurs,
independently of the selected execution environment.

Configuration shall use standard JSON and favor native
Spark functionality.

## Pipeline Structure

```json
{
    "name": "standardize_measurements",
    "description": "Standardize pigeon measurements.",
    "in": {
        "measurements": {
            "type": "file",
            "location": "bronze/source_files/measurements.csv",
            "format": "csv",
            "options": {
                "header": true
            }
        },
        "breeds": {
            "type": "table",
            "location": "bronze.breeds"
        }
    },
    "manipulate": [
        {
            "sql": "sql/silver/standardize_measurements.sql",
            "result": "measurements_inter"
        }
    ],
    "out": {
        "standardized_measurements": {
            "source": "measurements_inter",
            "type": "table",
            "location": "silver.standardized_measurements"
        }
    }
}
```

## Pipeline Properties

| Property | Type | Required |
| --- | --- | --- |
| name | String | Yes |
| description | String | No |
| in | Object | No |
| manipulate | Array | No |
| out | Object | No |
| defaults | Object | No |
| logging | Object | No |
| audit | Object | No |

- At least one processing operation is required.
- Omitted or empty processing sections are skipped.
- Processing stages are independently executable where
  their required datasets are available.

## Input Definitions

Input definitions are identified by logical dataset names.

| Property | Purpose |
| --- | --- |
| type | File or table |
| location | Logical source location |
| format | Native Spark data format |
| schema | Optional native Spark schema |
| options | Native Spark reader options |
| audit | Optional operation audit configuration |

- Each input is loaded as a DataFrame.
- Each DataFrame is registered as a temporary Spark view
  using its logical dataset name.
- Required native parameters must be supplied explicitly
  or through applicable defaults.
- Multiple input datasets are supported by the contract.

## Manipulation Definitions

Manipulation definitions are executed in array order.

| Property | Purpose |
| --- | --- |
| sql | Repository-relative SQL file location |
| result | Optional logical result dataset name |
| audit | Optional operation audit configuration |

- SQL files reference logical dataset names.
- Named results are registered as temporary Spark views.
- Subsequent SQL steps may reference previous results.
- Manipulation does not require intermediate persistence.
- Duplicate or ambiguous dataset definitions are rejected.
- SQL remains the primary transformation language.

## Output Definitions

Output definitions are identified by logical operation names.

| Property | Purpose |
| --- | --- |
| source | Logical source dataset name |
| type | File or table |
| location | Logical destination location |
| format | Native Spark data format |
| mode | Native Spark write mode |
| partitionBy | Native Spark partition columns |
| options | Native Spark writer options |
| audit | Optional operation audit configuration |

- Output source references must identify available datasets.
- Persistence remains independent of manipulation.
- Overwrite is the default write mode.
- Managed Delta tables are the default structured table
  persistence mechanism.
- Existing destination schema changes require explicit
  authorization.
- Multiple output datasets are supported by the contract.

## Location Resolution

- File locations are resolved against the environment
  storage root.
- Table locations are resolved against the environment
  catalog.
- SQL file locations are resolved against the project
  repository.
- Temporary views use logical dataset names.
- Pipeline configuration shall not redirect processing
  to another execution environment.

## Configuration Defaults

Defaults may be established at the project, environment
and pipeline levels.

```json
{
    "defaults": {
        "read": {
            "formats": {
                "csv": {
                    "options": {
                        "encoding": "UTF-8",
                        "delimiter": ",",
                        "inferSchema": false
                    }
                }
            }
        },
        "write": {
            "mode": "overwrite"
        }
    }
}
```

Configuration precedence, from highest to lowest:

1. Explicit operation configuration.
2. Pipeline defaults.
3. Environment defaults.
4. Project defaults.
5. Core defaults.
6. Native Spark behavior.

- Format-specific defaults override general operation
  defaults within the same configuration level.
- Individual options are merged according to precedence.
- Unconfigured native parameters retain Spark behavior.
- The core does not maintain an exhaustive registry of
  Spark formats or options.

## Logging Configuration

```json
{
    "logging": {
        "level": "INFO",
        "console": true,
        "persistent": false
    }
}
```

- Structured JSON is the standard log format.
- Operational storage locations are supplied through
  environment configuration.
- The core manages formatting, filenames and execution
  correlation.

## Audit Configuration

```json
{
    "audit": {
        "enabled": true,
        "persistent": false,
        "verify_destination": false
    }
}
```

Additional operation metrics may be configured using
native SQL expressions.

```json
{
    "audit": {
        "metrics": {
            "total_weight": "SUM(weight)",
            "total_wing_length": "SUM(wing_length)"
        }
    }
}
```

- Record counts are collected automatically when auditing
  is enabled.
- Additional metrics supplement default record counts.
- Audit collection favors native Spark and Delta metrics.
- Audit failures fail execution by default.
- Auditing remains independent of logging and data quality.
- Temporary execution-level overrides are supported through the
  audit_override argument of pipeline.prepare and pipeline.run.
  For example, {"enabled": true, "persistent": true} enables persisted
  audit records for a run without modifying source-controlled JSON.

## Execution Identification

The runtime accepts optional batch_id and correlation_id values through
pipeline.run. These are execution arguments, not new pipeline JSON
properties. A configured input or output key supplies the logical
operation name; a manipulation uses its result name or SQL path if
unnamed. Each operation receives a separate runtime UUID4.

See [Execution Metadata](execution-metadata.md).

For a complete property/type/default table see
[Configuration Reference](configuration-reference.md). For audit record
semantics and examples see [Operational Auditing](operational-auditing.md).

## Implementation Scope

This document defines the initial configuration contract.

Implementation shall proceed incrementally according to
the development roadmap. Configuration loading, validation,
location resolution and processing functionality are
separate implementation responsibilities.

## Governing Decisions

- Decision 011 - Logging and Operational Auditing.
- Decision 012 - SQL-First Data Processing.
- Decision 014 - Environment Configuration.
- Decision 015 - Native Spark Integration.
- Decision 016 - Audit Collection and Performance.
- Decision 018 - Pipeline Configuration Contract.
- Decision 023 - Dataset Lifecycle and Persistence.
