# Data Engineering Core - Getting Started

## 1. Introduction

Data Engineering Core provides reusable, configuration-driven
data engineering functionality for independent domain projects.

The framework is under active development and available
for initial developer use.

Currently supported functionality includes:

- Configuration loading, resolution and validation.
- Environment selection.
- Data access.
- SQL transformations.
- Data persistence.
- Pipeline coordination.
- Execution identification and status tracking.

See [Architecture](architecture.md) for implemented and
planned capabilities. Capabilities marked TBD have not
yet been implemented.

## 2. Prerequisites

Local development requires:

- Python 3.12 or later.
- Git.
- Access to the core repository.

Pipeline execution in Databricks requires:

- Access to a Databricks workspace.
- Access to compatible compute.
- Appropriate catalog, schema and storage permissions.

Linux, Windows and macOS are supported development targets.

A local Spark installation is not required for ordinary
development and unit testing.

## 3. Local Installation

Clone the core repository using its GitHub repository URL.

```bash
git clone <repository-url>
cd data_engineering_core
```

Create a Python virtual environment.

### Linux and macOS

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the core and its development dependencies.

```bash
python -m pip install -e ".[dev]"
python -m pip check
```

Verify the installed package.

```bash
python -c "import data_engineering_core"
python -c "from importlib.metadata import version; print(version('data-engineering-core'))"
```

An editable installation allows local source changes
to be available without reinstalling the package.

## 4. Automated Testing

From the core repository, run:

```bash
python -m pytest -q
```

Unit tests verify public interfaces, configuration behavior,
processing coordination and relevant failure conditions.

Databricks integration testing verifies actual platform
behavior and data processing.

Passing local unit tests does not replace platform
integration testing.

## 5. Databricks Installation

Create a Databricks Git folder for the core repository.

Create or clone the consuming domain project into a
separate Git folder.

An example workspace organization is:

```text
Workspace/
    data_engineering_core/
    domain_project/
    development_notebook
```

Pull the latest repository changes before installing
or updating the core.

From a notebook in the parent workspace directory:

```python
%pip install ./data_engineering_core
```

Restart Python when required:

```python
dbutils.library.restartPython()
```

Verify the installation:

```python
from data_engineering_core import pipeline
from importlib.metadata import version

print(version("data-engineering-core"))
```

When updating the core, pull the repository changes
and reinstall the package.

```python
%pip install --force-reinstall ./data_engineering_core
```

Restart Python again before importing the updated package.

Adjust installation paths to match the actual workspace
organization.

## 6. Consuming Project Organization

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

## 7. Project Configuration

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

## 8. Environment Configuration

Create config/environments/dev.json:

```json
{
    "catalog": "sandbox",
    "storage_root": "/Volumes/sandbox"
}
```

This example assumes the sandbox catalog is available.

Environment configuration determines where processing
occurs.

Environment selection is explicit. The core does not
automatically select a production environment.

See [Environment Configuration](environment.md).

## 9. Prepare Example Data

In Databricks, establish the required catalog schemas
and source volume.

The following assumes an existing sandbox catalog and
appropriate permissions.

```sql
CREATE SCHEMA IF NOT EXISTS sandbox.bronze;
CREATE SCHEMA IF NOT EXISTS sandbox.silver;

CREATE VOLUME IF NOT EXISTS sandbox.bronze.source_files;
```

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

## 10. SQL Transformation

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

## 11. Pipeline Configuration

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

## 12. Prepare and Execute a Pipeline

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
result = pipeline.run(
    spark=spark,
    project_root=project_root,
    project_config="config/project.json",
    environment_name="dev",
    pipeline_config="example.json",
)
```

The result contains execution metadata and named DataFrames.

```python
print(json.dumps(result["metadata"], indent=4))
print(result["datasets"].keys())
```

See [Pipeline Execution](pipeline-execution.md).

## 13. Verify Results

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

Automatic operational auditing is TBD. The verification
queries above are performed explicitly.

## 14. Execution Metadata

Each execution receives a unique execution identifier.

Related executions may share a correlation identifier.

```python
correlation_id = result["metadata"]["correlation_id"]
```

Supply this identifier to a subsequent pipeline using
the correlation_id parameter of pipeline.run.

Execution metadata includes project identification,
pipeline identification, environment, timestamps,
execution status and installed core package version.

See [Execution Metadata](execution-metadata.md).

Persistent execution metadata and failure metadata
reporting are TBD.

## 15. Independent Processing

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

Native Spark DataFrame functionality remains available.

See:

- [Data Access](data-access.md)
- [Data Manipulation](data-manipulation.md)
- [Data Persistence](data-persistence.md)

## 16. Current Limitations

The following capabilities remain under development:

- Application logging: TBD.
- Structured error reporting: TBD.
- Operational auditing: TBD.
- Source provenance: TBD.
- Persistent execution metadata: TBD.
- Temporary dataset isolation and cleanup: TBD.
- Configurable schema protection: TBD.
- Explicit cross-environment access: TBD.
- Additional configuration formats: TBD.

Temporary views currently use the supplied Spark session
and are not automatically removed.

Developers should avoid conflicting temporary view names
when sharing a Spark session.

Processing failures propagate native exceptions.

See [Development Roadmap](todo-list.md) for outstanding
implementation and integration requirements.

## 17. Troubleshooting

### Package Import Failure

Verify the Python environment and installed package.

In Databricks, verify the Git folder is current,
reinstall the package and restart Python.

### Configuration Failure

Verify project configuration, environment selection,
pipeline configuration and SQL file paths.

Use pipeline.prepare to inspect resolved configuration.

### Data Access Failure

Verify that the source exists and that the selected
compute and user have appropriate permissions.

Verify the resolved catalog and storage locations.

### SQL Failure

Verify logical dataset names, column names,
data types and native Spark SQL syntax.

### Persistence Failure

Verify destination permissions, schema compatibility,
write mode and native Spark options.

Inspect the original exception for platform-specific
failure information.

## 18. Further Reading

### Architecture and Governance

- [Architecture](architecture.md)
- [Architectural Decisions](decisions.md)
- [Development Roadmap](todo-list.md)

### Configuration

- [Project Configuration](project-configuration.md)
- [Environment Configuration](environment.md)
- [Pipeline Configuration](pipeline-configuration.md)
- [Configuration Precedence](configuration-precedence.md)

### Processing

- [Data Access](data-access.md)
- [Data Manipulation](data-manipulation.md)
- [Data Persistence](data-persistence.md)
- [Pipeline Execution](pipeline-execution.md)
- [Execution Metadata](execution-metadata.md)

### Development

- [Source Templates](source-templates.md)
- [Certification](certification.md)
