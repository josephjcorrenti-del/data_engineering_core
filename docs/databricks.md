# Databricks Usage

The initial integration environment uses Databricks, Spark Connect
serverless compute, Delta Lake and Unity Catalog. Use a development
catalog and appropriate permissions. Production infrastructure and
access policies belong to consuming projects.

## Databricks Installation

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

Select the intended Git branch and pull the latest repository changes
before installing or updating the core. Verify the Git revision when
testing a specific change.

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
import inspect
from data_engineering_core import pipeline, execution
from importlib.metadata import version

print(version("data-engineering-core"))
print(execution.__file__)
print(inspect.signature(pipeline.run))
assert "batch_id" in inspect.signature(pipeline.run).parameters
assert hasattr(execution, "persist")
assert hasattr(execution, "operation_manifest")
```

When updating the core, pull the repository changes
and reinstall the package.

```python
%pip install --force-reinstall --no-cache-dir ./data_engineering_core
```

Restart Python again before importing the updated package.

Adjust installation paths to match the actual workspace
organization.

### Install a built wheel instead

For consumption rather than developing core, use the verified wheel
from the intended revision. Make it available in an authorized workspace
file or Unity Catalog volume, and install using its actual path:

```python
%pip install /Volumes/sandbox/operations/packages/data_engineering_core-0.1.0-py3-none-any.whl
```

The packages volume in this example is illustrative and must already
exist. Restart Python when needed and verify the imported module and
version as above. Pin the exact revision or wheel checksum for
reproducibility; the current version number may be shared by multiple
development builds. Building the wheel and clean local installation were
verified; installing that specific wheel on Databricks still requires
verification if using this route. The Git-folder installation route
was used for the platform tests.

## Prepare Unity Catalog storage

Use the sandbox catalog only if it is the intended development
environment. The example needs its Bronze and Silver schemas, source
volume and operational volumes. If permitted, run:

```sql
CREATE SCHEMA IF NOT EXISTS sandbox.bronze;
CREATE SCHEMA IF NOT EXISTS sandbox.silver;
CREATE VOLUME IF NOT EXISTS sandbox.bronze.source_files;
CREATE SCHEMA IF NOT EXISTS sandbox.operations;
CREATE VOLUME IF NOT EXISTS sandbox.operations.logs;
CREATE VOLUME IF NOT EXISTS sandbox.operations.audits;
CREATE VOLUME IF NOT EXISTS sandbox.operations.errors;
CREATE VOLUME IF NOT EXISTS sandbox.operations.executions;
CREATE VOLUME IF NOT EXISTS sandbox.operations.provenance;
```

Ask an administrator for required catalog, schema, volume and table
privileges when needed. Do not create or overwrite production objects
for these examples. Configured file paths are relative to storage_root;
a Unity Catalog path includes catalog, schema and volume.

## Execute and inspect

Follow the [Getting Started](getting-started.md) tutorial for project
configuration and a runnable pipeline with three synthetic rows.
For operational SQL queries use the linked logging, auditing, error,
execution and provenance guides. SQL warehouse access to operational
records is independent of the Python pipeline; SQL queries require
appropriate storage privileges.

## Observed platform behavior

These are observations from the 28-Dec-2026 integration environment,
not universal Spark guarantees.

| Test | Observation |
| --- | --- |
| Native read parameters | CSV header=true returned five records; header=false with an explicit schema returned six. Independent catalog read returned five. |
| Native write parameters | Spark Connect rejected mode="errorifexists" with UNSUPPORTED_OPERATION. Mode="error" succeeded; the resulting table had five records and partitionColumns=["breed"]. |
| Delta userMetadata | A newly created table's initial CREATE TABLE AS SELECT showed null userMetadata both through core and the native Spark control write. Do not assume all Delta commits preserve the writer option. |
| Audited Delta writes | The earlier Bronze/Silver integration obtained submitted and committed counts of five for both writes. Missing commit metadata must be treated as unavailable rather than zero. |
| Temporary view lifecycle | The prior unscoped implementation left views in the supplied session. In Spark Connect, dropping a referenced view can invalidate DataFrames even after a prior action. Managed scope behavior was verified on 29-Dec-2026. |

Do not replace unsupported native parameters silently. Check the native
exception and use a platform-supported spelling or option. When testing
new native functionality compare against native Spark in the same
compute environment. No synthetic experiment establishes support for
every native format, mode or option.

## Verify managed temporary views

Install the revision containing view.scope and restart Python before
running this verification. The following uses unique temporary names,
does not modify catalog tables or files and tests Spark Connect
directly:

```python
from uuid import uuid4
from pyspark.errors import AnalysisException
from data_engineering_core import view

owned = f"scope_owned_{uuid4().hex}"
caller = f"scope_caller_{uuid4().hex}"
spark.range(7).createTempView(caller)
try:
    for _ in range(2):
        with view.scope(spark):
            view.register(spark.range(5), owned)
            result = spark.sql(f"SELECT id FROM {owned}")
            assert result.count() == 5
        assert not spark.catalog.tableExists(owned)
        assert spark.table(caller).count() == 7

    # A collision must not replace or remove an external view.
    collision_attempted = False
    try:
        with view.scope(spark):
            view.register(spark.range(5), owned)
            collision_attempted = True
            view.register(spark.range(1), caller)
    except AnalysisException as exc:
        assert collision_attempted
        print(type(exc).__name__, "collision rejected")
    else:
        raise AssertionError("Expected existing view collision")
    assert not spark.catalog.tableExists(owned)
    assert spark.table(caller).count() == 7

    original = RuntimeError("Intentional processing failure")
    try:
        with view.scope(spark):
            view.register(spark.range(5), owned)
            raise original
    except RuntimeError as exc:
        assert exc is original
    else:
        raise AssertionError("Expected original exception")
    assert not spark.catalog.tableExists(owned)
finally:
    spark.catalog.dropTempView(caller)
print("Managed view scope verification passed")
```

Then execute the configured pipeline example in
[Getting Started](getting-started.md) inside its managed scope, confirm
views are absent on exit, and confirm the persisted destination is still
readable. In a notebook with preexisting unscoped integration views,
use a fresh compatible session or distinct controlled names rather
than dropping other callers' views.

See [Troubleshooting](troubleshooting.md).
