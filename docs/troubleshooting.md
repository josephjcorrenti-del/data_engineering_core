# Troubleshooting

Inspect the original exception first. Use persisted operational records
when available; failures before required configuration or execution
metadata is available may not have persistent records.

### Package Import Failure

Verify the Python environment and installed package.

In Databricks, verify the Git folder is on the intended branch and
revision, reinstall the package without cache and restart Python.
The installed version number alone may not distinguish Git revisions.

### Configuration Failure

Verify project configuration, environment selection,
pipeline configuration and SQL file paths.

Use pipeline.prepare to inspect resolved configuration. A path
containment ValueError indicates a project configuration, directory,
pipeline configuration or SQL path resolving outside its designated
boundary. Check symbolic links as well as the supplied path. Use
project-relative configuration paths; independent file APIs remain
available when explicitly reading a different filesystem location.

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
### Temporary view conflicts or missing views

With view.scope(spark), core uses createTempView and rejects existing
names. Do not delete or overwrite another caller's view to avoid a
collision; use an unused compatible execution session or distinct
logical names. Without a scope, core retains createOrReplaceTempView
behavior and the caller owns cleanup. Spark Connect can resolve views
again on later actions. Complete dependent DataFrame actions within
the scope, or read a persisted destination again. If cleanup fails,
inspect the original exception and the session's owned view names;
do not indiscriminately drop all views. See
[Pipeline Execution](pipeline-execution.md).

### Audit metric unavailable or incorrect

Check the audit operation, metric method and status before comparing
values. A missing correlated Delta commit is not zero committed rows.
Compare counts at the same grain; destination verification can include
preexisting or concurrent data. Invalid aggregate expressions fail
processing. Refer to [Operational Auditing](operational-auditing.md).

### No persistent operational records

Check the selected environment, resolved storage locations, flags for
logging and auditing, and access permissions. Error and execution
persistence depend on the respective configured storage locations.
Provenance persistence must be explicitly requested. For a failed
pipeline, the original exception propagates instead of a result
dictionary; inspect records that were persisted before failure.
If execution.start fails, look for uninitialized_*.json files in the
configured error directory. These are standalone error incidents with
null execution IDs, not failed execution metadata files. No persistent
record is guaranteed if validated environment storage cannot be resolved.

### Native writer mode or option rejected

Compare the failing parameter with a native Spark call in the same
runtime. In the tested Databricks environment, errorifexists was
rejected but error worked. See [Databricks Usage](databricks.md).
