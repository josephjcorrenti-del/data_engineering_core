# Data Engineering Core - Getting Started

Use this guide to run your first configuration-driven pipeline, read its
results and inspect the operational records. For contributing to core,
see [Developer Setup and Distribution](developer-setup.md).
See the [User Guide](user-guide.md) for the complete documentation map.

## 1. Install core

Core is a Python 3.12+ package. Obtain an approved wheel from the core
maintainer, then install it in your project's Python environment:

```bash
python -m pip install /path/to/data_engineering_core-0.1.0-py3-none-any.whl
python -m pip check
python -c "from importlib.metadata import version; print(version('data-engineering-core'))"
```

Use the actual wheel path and version. Core has no mandatory runtime
dependencies; Spark processing requires a compatible Spark session.
For local Spark use the optional spark dependency (PySpark 4.x) and a
compatible Java environment. In Databricks use the runtime-provided
Spark session. See [Databricks Usage](databricks.md) for the verified
Git-folder installation method and compute setup.

## 2. Prepare a development environment

The tutorial uses Databricks with an existing sandbox development
catalog. Follow [Databricks Usage](databricks.md) to provision the
required schemas and volumes, then create your separate consuming
project. The example is intentionally synthetic. Never overwrite
original research source material.

## 3. Consuming Project Organization

The core and consuming projects remain independent.

A consuming project may use the following organization:

```text
domain_project/
    config/
        project.json
        environments/
            dev.json
        pipelines/
            example.json
    sql/
        standardize.sql
    docs/
    tests/
```

Domain-specific SQL, configuration, data architecture
and processing policies belong to the consuming project.

The core must not depend on the consuming project.

## 4. Project Configuration

Create config/project.json:

```json
{
    "name": "domain_project",
    "description": "Example consuming project.",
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
                        "header": true,
                        "inferSchema": false,
                        "mode": "FAILFAST"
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

Project configuration establishes common settings,
directory organization and processing defaults.

See [Project Configuration](project-configuration.md).

## 5. Environment Configuration

Create config/environments/dev.json:

```json
{
    "catalog": "sandbox",
    "storage_root": "/Volumes/sandbox",
    "operations": {
        "logs": "operations/logs",
        "audits": "operations/audits",
        "errors": "operations/errors",
        "executions": "operations/executions",
        "provenance": "operations/provenance"
    },
    "logging": {
        "level": "INFO",
        "console": true,
        "persistent": true
    }
}
```

This example assumes the sandbox catalog is available.

Environment configuration determines where processing
occurs.

Environment selection is explicit. The core does not
automatically select a production environment.

See [Environment Configuration](environment.md).

## 6. Prepare Example Data

Create a synthetic CSV source file from a Python notebook:

```python
dbutils.fs.put(
    "/Volumes/sandbox/bronze/source_files/example.csv",
    "id,name,amount\n1,Alpha,100\n2,Beta,200\n3,Gamma,300\n",
    True,
)
```

This example overwrites the synthetic example file
when repeated. Do not use this behavior for original
acquired research data.

## 7. SQL Transformation

Create sql/standardize.sql:

```sql
SELECT
    CAST(id AS INT) AS id,
    name,
    CAST(amount AS INT) AS amount
FROM measurements
```

SQL references logical dataset names rather than
physical storage locations.

See [Data Manipulation](data-manipulation.md).

## 8. Pipeline Configuration

Create config/pipelines/example.json:

```json
{
    "name": "example.standardize",
    "description": "Read, standardize and persist example data.",
    "in": {
        "measurements": {
            "type": "file",
            "location": "bronze/source_files/example.csv",
            "format": "csv"
        }
    },
    "manipulate": [
        {
            "sql": "sql/standardize.sql",
            "result": "standardized"
        }
    ],
    "out": {
        "standardized": {
            "source": "standardized",
            "type": "table",
            "location": "silver.example_measurements"
        }
    }
}
```

The pipeline defines:

- Named input datasets.
- Ordered SQL manipulation steps.
- Named output destinations.

Read, manipulate and write are independently executable.
Individual processing stages are optional.

See [Pipeline Configuration](pipeline-configuration.md)
and [Configuration Precedence](configuration-precedence.md).

## 9. Prepare and Execute a Pipeline

From a Databricks notebook:

```python
from pathlib import Path
from data_engineering_core import pipeline

project_root = Path("domain_project").resolve()
```

Adjust project_root to the actual consuming project
directory.

Configuration may be prepared and inspected independently
before execution:

```python
import json

config = pipeline.prepare(
    project_root=project_root,
    project_config="config/project.json",
    environment_name="dev",
    pipeline_config="example.json",
)

print(json.dumps(config, indent=4))
```

Run the complete pipeline:

```python
from data_engineering_core import view

with view.scope(spark):
    result = pipeline.run(
        spark=spark,
        project_root=project_root,
        project_config="config/project.json",
        environment_name="dev",
        pipeline_config="example.json",
        correlation_id="example_verification",
        audit_override={"enabled": True, "persistent": True},
    )
    assert result["datasets"]["standardized"].count() == 3
```

The result contains execution metadata, named DataFrames and audit
records. The execution-level override enables persisted audits for
this run without changing the JSON configuration.

The scope cleans up its owned temporary views. Use the example in an
unused development Spark session: existing views named measurements
or standardized cause a collision rather than being overwritten.
Complete actions on dependent DataFrames before leaving the context.
The metadata, audit records and persisted Silver table remain
available; printing dataset dictionary keys does not evaluate its
DataFrames.

```python
print(json.dumps(result["metadata"], indent=4))
print(result["datasets"].keys())
print(json.dumps(result["audits"], indent=4))
```

See [Pipeline Execution](pipeline-execution.md).

## 10. Verify Results

Inspect the persisted table:

```sql
SELECT *
FROM sandbox.silver.example_measurements
ORDER BY id;
```

Inspect its schema:

```sql
DESCRIBE TABLE sandbox.silver.example_measurements;
```

Verify record counts and important values:

```sql
SELECT
    COUNT(*) AS record_count,
    SUM(amount) AS total_amount
FROM sandbox.silver.example_measurements;
```

Expected results:

| Metric | Expected value |
| --- | --- |
| Record count | 3 |
| Total amount | 600 |

The id and amount columns should have integer data types.

Verify execution status:

```python
assert result["metadata"]["status"] == "success"
```

The example uses overwrite persistence. Repeating the
pipeline against unchanged source data should produce
the same three records.

With auditing enabled, configured processing automatically collects
record counts for the configured read, named SQL result and write. Supported Delta writes
also collect committed row counts from transaction history. The SQL
queries above provide independent destination checks; they do not
replace the operational audit records. Additional sums and other
aggregation metrics can be configured for relevant operations using
the [Pipeline Configuration](pipeline-configuration.md) contract.
Automatic reconciliation is not part of the initial core. See
[Operational Auditing](operational-auditing.md).

## 11. Execution Metadata

Each execution receives a unique execution identifier and a batch
identifier. Supply the batch_id from one run to additional related
pipeline.run calls to keep them in the same batch. Each execution
and configured processing operation still receives its own UUID4.
Optional caller-defined correlation IDs default to null.

```python
metadata = result["metadata"]
batch_id = metadata["batch_id"]
execution_id = metadata["execution_id"]
assert metadata["status"] == "success"
assert all(op["status"] == "success" for op in metadata["operations"])
print(batch_id, execution_id)
```

Execution metadata includes project, pipeline, environment, UTC
timestamps, status, the ordered operation manifest and core version.
The example enables execution and error persistence through its
environment storage configuration. Successful read audits remain
available if a later manipulation fails.

Read the persisted execution and audit records independently through
Databricks SQL. Replace <execution-id> with the printed identifier:

```sql
WITH operations AS (
    SELECT e.batch_id, e.execution_id, e.pipeline,
           o.sequence, o.operation_id, o.operation, o.status
    FROM read_files(
        '/Volumes/sandbox/operations/executions/',
        format => 'json', multiLine => true,
        recursiveFileLookup => true
    ) e
    LATERAL VIEW explode(e.operations) ops AS o
    WHERE e.execution_id = '<execution-id>'
), audits AS (
    SELECT *
    FROM read_files(
        '/Volumes/sandbox/operations/audits/',
        format => 'json', multiLine => true,
        recursiveFileLookup => true
    )
    WHERE execution.execution_id = '<execution-id>'
)
SELECT o.pipeline, o.sequence, o.operation, o.status,
       a.audit_id, a.metrics.record_count.value AS record_count
FROM operations o
LEFT JOIN audits a
    ON o.execution_id = a.execution.execution_id
    AND o.operation_id = a.execution.operation_id
ORDER BY o.sequence;
```

The synthetic example returns three successful operations, each
with a count of three. This exact query was verified in Databricks on
29-Dec-2026.

See [Execution Metadata](execution-metadata.md),
[Application Logging](application-logging.md) and
[Error Handling](error-handling.md).

## 12. Independent Processing

Developers are not required to use the complete
pipeline interface.

Individual processing capabilities remain available.

```python
from data_engineering_core import read, manipulate, write

dataframe = read.table(
    spark,
    "sandbox.silver.example_measurements",
)

summary = manipulate.sql(
    spark,
    """
    SELECT COUNT(*) AS record_count
    FROM sandbox.silver.example_measurements
    """,
)

summary.show()
```

To write independently to a separate tutorial table, choose the mode
explicitly. Overwrite replaces existing data:

```python
write.table(
    dataframe, "sandbox.silver.example_measurements_copy",
    mode="overwrite",
)
```

Direct wrappers do not automatically create pipeline execution metadata
or audit records. Native Spark DataFrame functionality remains available.

See:

- [Data Access](data-access.md)
- [Data Manipulation](data-manipulation.md)
- [Data Persistence](data-persistence.md)

## Tutorial verification

On 29-Dec-2026, the documented configuration and SQL examples were
executed in a disposable domain_project using the Git-folder
installation route (core 0.1.0, execution-metadata-verification branch).
Execution 2ca41c61-3787-41c5-964f-23b79875063c recorded successful read,
manipulation and write operations. The verified result had three rows,
integer id and amount, string name, and an amount sum of 600. All three
persisted audits joined to their operations, with record counts of
three. Managed views were cleaned up and independent read, SQL and
copy-table write passed.

## 13. Current limitations

Managed view scopes reject collisions and clean up their owned views.
Unscoped calls retain caller-managed registration and cleanup. Managed
scopes do not isolate concurrent work in the same Spark session.
Do not evaluate DataFrames that still depend on a dropped view.
Managed scope verification passed in local Spark and Databricks.
Expanded data quality,
reconciliation, cross-environment access and expanded schema policies
are not part of the initial core.

See [Troubleshooting](troubleshooting.md),
[Databricks Usage](databricks.md) and the
[Development Roadmap](todo-list.md) for remaining requirements.

## 14. Next steps

Use the [User Guide](user-guide.md) to explore configuration, independent
processing, operational auditing, provenance and the Python API.
