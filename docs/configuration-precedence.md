# Configuration Precedence

## Purpose

Configuration precedence establishes predictable behavior
when settings are defined at multiple configuration levels.

The core shall resolve configuration consistently while
preserving project ownership and native Spark behavior.

## Precedence Order

From highest to lowest priority:

1. Explicit operation configuration.
2. Pipeline configuration.
3. Environment configuration.
4. Project configuration.
5. Core defaults.
6. Native Spark behavior.

Explicit execution-level audit overrides take precedence
over configured audit settings. Within each project, environment and
pipeline level, read/write defaults (including applicable format-specific
defaults) override that level's common audit settings. The explicit
operation audit and execution override are applied last. Logging is
resolved at core/project/environment/pipeline levels only. See
[Configuration Reference](configuration-reference.md).

## Merge Rules

| Configuration Value | Behavior |
| --- | --- |
| Missing property | Inherit |
| String | Replace |
| Number | Replace |
| Boolean | Replace |
| Object | Recursively merge |
| Array | Replace |
| Empty array | Clear inherited array |
| Empty object | Retain inherited properties |
| Explicit null | Reject unless specifically supported |

- Explicit false and zero values shall be respected.
- Arrays shall not be appended or concatenated.
- Omitted properties shall inherit applicable
  lower-priority values.
- Unconfigured native Spark parameters shall not be
  unnecessarily supplied to Spark.

## Format-Specific Defaults

- General operation defaults apply across formats.
- Format-specific defaults override general defaults
  within the same configuration level.
- Higher-priority configuration levels override
  lower-priority configuration levels.
- Individual native Spark options are merged according
  to configuration precedence.

## Configuration Example

Project read defaults:

```json
{
    "defaults": {
        "read": {
            "options": {
                "encoding": "UTF-8",
                "delimiter": "|",
                "header": false
            }
        }
    }
}
```

Pipeline read defaults:

```json
{
    "defaults": {
        "read": {
            "formats": {
                "csv": {
                    "options": {
                        "delimiter": ","
                    }
                }
            }
        }
    }
}
```

Explicit CSV input options:

```json
{
    "options": {
        "header": true
    }
}
```

Effective reader options:

```json
{
    "encoding": "UTF-8",
    "delimiter": ",",
    "header": true
}
```

## Array Replacement

Given an inherited partition configuration:

```json
{
    "partitionBy": ["year", "month"]
}
```

A higher-priority configuration may replace it:

```json
{
    "partitionBy": ["breed_id"]
}
```

The effective partition configuration contains only
breed_id.

An explicit empty array clears inherited partition
columns.

## Configuration Boundaries

- Merge rules apply only to eligible defaults and settings.
- Entire configuration documents shall not be merged
  indiscriminately.
- Project identification and directory organization
  remain project responsibilities.
- Environment selection and physical infrastructure
  remain environment responsibilities.
- Processing definitions remain pipeline responsibilities.
- Configuration shall not silently redirect processing
  to another environment.
- Any applicable operation attribute may be inherited
  from project, environment or pipeline defaults.
- Required operation attributes shall be validated
  after precedence resolution.
- Inherited logical locations shall be resolved against
  the selected environment.

## Implementation Scope

This document defines configuration precedence and
merge behavior.

Configuration loading, validation, merge implementation
and automated testing remain separate responsibilities.

No additional configuration removal syntax is introduced.

## Governing Decisions

- Decision 014 - Environment Configuration.
- Decision 015 - Native Spark Integration.
- Decision 016 - Audit Collection and Performance.
- Decision 018 - Pipeline Configuration Contract.

## Configuration Resolution Interface

The core exposes `configuration.resolve_configuration()` to resolve
project, environment and pipeline configuration.

The resolver:

- Performs structural validation before resolution.
- Applies configuration precedence and format-specific defaults.
- Resolves logging and auditing settings.
- Supports execution-level audit overrides.
- Supports caller-provided logical datasets.
- Performs effective configuration validation.
- Returns a new dictionary without modifying the original configuration.

The resolved configuration contains separate project, environment,
pipeline, logging and audit sections.

Cross-environment reads and writes are currently restricted.
Expanded cross-environment access is deferred to the backlog.