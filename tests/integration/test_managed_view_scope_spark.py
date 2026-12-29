########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261229
# Description:         Local Spark verification of managed view lifecycle.
#
########################################################################

"""Verify managed views through Spark and complete configured pipelines."""

import json
from uuid import uuid4

import pytest

from data_engineering_core import pipeline, view


@pytest.fixture
def lifecycle_project(tmp_path):
    """Create isolated pipeline settings and names for each test."""
    suffix = uuid4().hex
    input_name = f"lifecycle_input_{suffix}"
    output_name = f"lifecycle_output_{suffix}"
    files = {
        "config/project.json": {
            "name": "view_lifecycle_test",
            "directories": {
                "environments": "config/environments",
                "pipelines": "config/pipelines",
                "sql": "sql",
            },
        },
        "config/environments/dev.json": {
            "catalog": "unused",
            "storage_root": tmp_path.as_posix(),
        },
        "config/pipelines/managed.json": {
            "name": "integration.managed",
            "in": {
                input_name: {
                    "type": "file",
                    "location": "source.csv",
                    "format": "csv",
                    "schema": "id INT",
                    "options": {"header": True},
                },
            },
            "manipulate": [
                {"sql": "sql/transform.sql", "result": output_name}
            ],
            "out": {
                "persisted": {
                    "source": output_name,
                    "type": "file",
                    "format": "parquet",
                    "location": "destination",
                    "mode": "overwrite",
                }
            },
        },
    }
    for name, contents in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(contents), encoding="utf-8")
    sql_path = tmp_path / "sql/transform.sql"
    sql_path.parent.mkdir()
    sql_path.write_text(
        f"SELECT id FROM {input_name} WHERE id >= 2",
        encoding="utf-8",
    )
    (tmp_path / "source.csv").write_text(
        "id\n0\n1\n2\n3\n4\n",
        encoding="utf-8",
    )
    return tmp_path, input_name, output_name


def _run(spark, project_root):
    return pipeline.run(
        spark,
        project_root,
        "config/project.json",
        "dev",
        "managed.json",
        audit_override={"enabled": False},
    )


def test_managed_pipeline_results_and_cleanup(spark, lifecycle_project):
    root, input_name, output_name = lifecycle_project
    caller_name = f"lifecycle_caller_{uuid4().hex}"
    spark.range(7).createTempView(caller_name)
    try:
        for _ in range(2):
            with view.scope(spark):
                result = _run(spark, root)
                assert result["metadata"]["status"] == "success"
                assert result["datasets"][output_name].count() == 3
                assert spark.catalog.tableExists(input_name)
                assert spark.catalog.tableExists(output_name)

            assert not spark.catalog.tableExists(input_name)
            assert not spark.catalog.tableExists(output_name)
            assert spark.table(caller_name).count() == 7
            assert spark.read.parquet(
                (root / "destination").as_posix()
            ).count() == 3
    finally:
        spark.catalog.dropTempView(caller_name)


def test_managed_pipeline_cleans_up_on_sql_failure(spark, lifecycle_project):
    from pyspark.errors import ParseException

    root, input_name, output_name = lifecycle_project
    (root / "sql/transform.sql").write_text(
        "SELEC id", encoding="utf-8"
    )
    with pytest.raises(ParseException):
        with view.scope(spark):
            _run(spark, root)
    assert not spark.catalog.tableExists(input_name)
    assert not spark.catalog.tableExists(output_name)
    assert not (root / "destination").exists()


def test_managed_scope_preserves_existing_views(spark):
    from pyspark.errors import AnalysisException

    owned = f"lifecycle_owned_{uuid4().hex}"
    caller_name = f"lifecycle_caller_{uuid4().hex}"
    spark.range(7).createTempView(caller_name)
    try:
        with pytest.raises(AnalysisException):
            with view.scope(spark):
                view.register(spark.range(2), owned)
                view.register(spark.range(1), caller_name)
        assert not spark.catalog.tableExists(owned)
        assert spark.table(caller_name).count() == 7
    finally:
        spark.catalog.dropTempView(caller_name)


def test_managed_scope_with_caller_datasets(spark, tmp_path):
    input_name = f"lifecycle_input_{uuid4().hex}"
    result_name = f"lifecycle_result_{uuid4().hex}"
    (tmp_path / "transform.sql").write_text(
        f"SELECT id FROM {input_name} WHERE id >= 2",
        encoding="utf-8",
    )
    config = {
        "pipeline": {
            "manipulate": [
                {"sql": "transform.sql", "result": result_name}
            ],
        },
    }
    with view.scope(spark):
        result = pipeline.execute(
            spark, config, tmp_path,
            datasets={input_name: spark.range(5)},
        )
        assert result[result_name].count() == 3
    assert not spark.catalog.tableExists(input_name)
    assert not spark.catalog.tableExists(result_name)
