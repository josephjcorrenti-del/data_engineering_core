# Configuration Reference

Use standard JSON objects, arrays, strings, numbers and Boolean values.
Do not use JSON comments or explicit null values in processing settings.
Omit a property to inherit its default when eligible. Unknown top-level
properties are rejected. Native read and write parameters are passed to
Spark; an accepted JSON configuration does not guarantee that the
selected runtime supports every native parameter.

## Configuration files

| File | Purpose |
| --- | --- |
| Project JSON | Project identity, configuration directories and common defaults |
| Environment JSON | Selected catalog, storage root, operational locations and environment overrides |
| Pipeline JSON | Logical pipeline identity, processing operations and overrides |

pipeline.prepare reads the three documents, resolves defaults and
validates the effective configuration without processing data. Use
pipeline.run for a complete tracked execution. Both accept an optional
audit_override dictionary. Batch, correlation and Git commit identifiers
are runtime arguments to run, not JSON configuration properties.

## Project

| Property | Type | Required / default |
| --- | --- | --- |
| name | String | Required, nonempty |
| description | String | Optional, no default |
| directories | Object | Required |
| directories.environments | String | Required, project-relative |
| directories.pipelines | String | Required, project-relative |
| directories.sql | String | Required when manipulation is configured |
| defaults | Object | Optional, merge with core defaults |
| logging | Object | Optional, merge with core settings |
| audit | Object | Optional, merge with core settings |

See [Project Configuration](project-configuration.md). The directory
names are not fixed by core. SQL step paths are relative to the project
root and must include the appropriate directory; directories.sql is
required for pipelines with manipulation, but is not automatically
prepended to the step path.

## Environment

| Property | Type | Required / default |
| --- | --- | --- |
| catalog | String | Required, nonempty |
| storage_root | String | Required, nonempty |
| operations | Object | Optional, required when corresponding persistence is used |
| operations.logs | String | Required if persistent logging enabled |
| operations.audits | String | Required if any enabled operation uses persistent auditing |
| operations.errors | String | Optional; enables structured error persistence |
| operations.executions | String | Optional; enables completed execution persistence |
| operations.provenance | String | Required for explicitly persisted provenance |
| operations.quality | String | Optional; reserved for planned data quality storage |
| defaults | Object | Optional, inherits project defaults |
| logging | Object | Optional, inherits project settings |
| audit | Object | Optional, inherits project settings |

All operations paths are relative to storage_root. Example:
storage_root "/Volumes/sandbox" plus operations.logs "operations/logs"
resolves to "/Volumes/sandbox/operations/logs". No environment name is
selected automatically. The environment name is the case-sensitive stem
of the selected JSON file. See [Environment Configuration](environment.md).

## Pipeline

| Property | Type | Required / default |
| --- | --- | --- |
| name | String | Required, nonempty logical pipeline name |
| description | String | Optional, no default |
| in | Object | Optional; empty/missing skips reads |
| manipulate | Array of objects | Optional; empty/missing skips SQL |
| out | Object | Optional; empty/missing skips writes |
| defaults | Object | Optional, inherits environment defaults |
| logging | Object | Optional, inherits environment settings |
| audit | Object | Optional, inherits environment settings |

At least one operation across the three sections is required. Reads
and writes execute in the order of the JSON object keys as loaded by
Python; SQL steps execute in array order.

### Input definition

Each in key is the logical dataset name.

| Property | Type | Required after resolution / default |
| --- | --- | --- |
| type | String | Required: file or table |
| location | String | Required; relative file path or schema.table |
| format | String | Required for file; no generic core reader default |
| schema | Native Spark reader parameter | Optional; e.g. DDL schema string |
| options | Object | Optional; no core option defaults |
| audit | Object | Optional; inherited settings |
| Other reader parameters | Native Spark | Passed through to the selected reader |

### SQL manipulation definition

| Property | Type | Required / default |
| --- | --- | --- |
| sql | String | Required; project-relative SQL file path |
| result | String | Optional; no named dataset if omitted |
| audit | Object | Optional; inherited settings |

No additional properties are accepted on SQL step definitions.
Use a named result to make the DataFrame available to subsequent SQL
or writes and to collect result audit metrics.

### Output definition

Each out key is the logical write operation name, which need not equal
its source dataset name.

| Property | Type | Required after resolution / default |
| --- | --- | --- |
| source | String | Required; available dataset name, case-insensitive |
| type | String | Required: file or table |
| location | String | Required; relative file path or schema.table |
| format | String | Required; configured table defaults to delta and rejects other formats; file requires a format |
| mode | String | overwrite unless overridden; native mode |
| partitionBy | String or array of strings | Optional; native partition columns |
| options | Object | Optional; native options |
| audit | Object | Optional; inherited settings |
| Other writer parameters | Native Spark | Passed through to selected writer |

Configured locations may inherit from defaults. Absolute file paths,
URI schemes, drive-qualified paths and parent traversal are rejected
in relative configured paths. Local preparation also checks resolved
path containment for the project configuration, configured directories,
pipeline configuration and SQL files, including symbolic links.
Explicit project and pipeline configuration paths supplied by callers
may be absolute only within their respective allowed directories.
Configured table locations must use
schema.table, not catalog.schema.table. Direct API wrappers accept
physical locations and do not impose the configured environment
validation. Native permissions remain applicable.

Input names, named SQL results and caller-provided dataset names must
be distinct case-insensitively. Output source references must identify
an available logical dataset. SQL analysis and native option validation
still occur in Spark. See [Pipeline Configuration](pipeline-configuration.md).

## Shared defaults

Defaults may be defined in project, environment and pipeline files.

| Property | Type | Default |
| --- | --- | --- |
| defaults.read | Object | No core read defaults |
| defaults.write | Object | mode: overwrite |
| defaults.read.formats | Object keyed by format name | Empty |
| defaults.write.formats | Object keyed by format name | Empty |

Each operation default object may contain applicable read/write properties
including options and audit. Each formats entry is an operation settings
object; nested formats are not allowed. Format-specific settings
override general settings at the same level. Higher configuration
levels override lower ones. Required effective attributes may come
from any applicable level. Managed table output format defaults to
delta when no format is specified.

## Shared logging and audit settings

| Property | Type | Core default |
| --- | --- | --- |
| logging.level | String | INFO |
| logging.console | Boolean | true |
| logging.persistent | Boolean | false |
| logging.capture_parameters | Boolean | false |
| logging.levels | Object of namespace to level string | Empty |
| audit.enabled | Boolean | true |
| audit.persistent | Boolean | false |
| audit.verify_destination | Boolean | false |
| audit.metrics | Object of metric name to SQL aggregate expression string | Empty |

Logging settings are supported at project, environment and pipeline
levels, not as operation-level logging properties. Audit settings also
support read/write defaults (including format-specific defaults),
operation-level audit and run/prepare audit_override. For a named SQL
step, audit settings inherit the common audit settings and the
step override. Destination verification only applies to writes.

Log levels are validated against Python's named logging levels; the
most specific namespace wins. Audit metric names are case-insensitively
unique and cannot use reserved core names. See
[Application Logging](application-logging.md) and
[Operational Auditing](operational-auditing.md).

## Resolution and validation

Lowest to highest precedence for ordinary processing settings:
core, project, environment, pipeline, explicit operation.
Logging: core, project, environment, pipeline.
Audit: at each of core/project/environment/pipeline, top-level audit
then applicable read/write defaults and their format-specific audit;
then explicit operation audit, then execution override. For manipulation,
there are no read/write defaults.

Objects merge recursively, arrays replace, scalars replace, missing
values inherit. Empty objects retain inherited properties; empty arrays
clear inherited arrays. No explicit null or custom removal syntax is
provided for processing settings.

See [Configuration Precedence](configuration-precedence.md) for
worked examples and [Python API Reference](python-api.md) for the
configuration module functions.
