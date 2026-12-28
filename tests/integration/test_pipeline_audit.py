########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261216
# Description:         Spark pipeline auditing integration tests.
#
########################################################################

import json

import pytest

from data_engineering_core import pipeline


@pytest.fixture
def audit_project(tmp_path):
    files = {
        "config/project.json": {
            "name": "audit_test",
            "directories": {
                "environments": "config/environments",
                "pipelines": "config/pipelines",
                "sql": "sql",
            },
            "logging": {
                "console": False,
                "persistent": False,
            },
            "audit": {
                "enabled": True,
                "persistent": True,
                "metrics": {
                    "weight_sum": "SUM(weight_g)",
                    "weight_min": "MIN(weight_g)",
                    "weight_max": "MAX(weight_g)",
                    "weight_avg": "AVG(weight_g)",
                },
            },
        },
        "config/environments/dev.json": {
            "catalog": "spark_catalog",
            "storage_root": str(tmp_path / "storage"),
            "operations": {
                "audits": "operations/audits",
            },
        },
        "config/pipelines/measurements.json": {
            "name": "measurements",
            "in": {
                "measurements": {
                    "type": "file",
                    "location": "bronze/measurements.csv",
                    "format": "csv",
                    "options": {
                        "header": True,
                        "inferSchema": True,
                    },
                },
            },
            "manipulate": [
                {
                    "sql": "sql/filter.sql",
                    "result": "measurements_inter",
                },
            ],
            "out": {
                "measurements": {
                    "source": "measurements_inter",
                    "type": "file",
                    "location": "silver/measurements",
                    "format": "parquet",
                    "mode": "overwrite",
                    "audit": {
                        "verify_destination": True,
                    },
                },
            },
        },
    }

    for name, contents in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(contents),
            encoding="utf-8",
        )

    source = tmp_path / "storage/bronze/measurements.csv"
    source.parent.mkdir(parents=True)

    source.write_text(
        "pigeon_id,breed,weight_g\n"
        "1,Fantail,350\n"
        "2,Carrier,420\n"
        "3,Tumbler,310\n"
        "4,Fantail,365\n"
        "5,Carrier,435\n",
        encoding="utf-8",
    )

    sql = tmp_path / "sql/filter.sql"
    sql.parent.mkdir(parents=True)

    sql.write_text(
        "SELECT * FROM measurements WHERE weight_g >= 400",
        encoding="utf-8",
    )

    return tmp_path


def run_pipeline(spark, root, **kwargs):
    return pipeline.run(
        spark,
        root,
        "config/project.json",
        "dev",
        "measurements.json",
        **kwargs,
    )


def update_definition(root, update):
    path = root / "config/pipelines/measurements.json"
    definition = json.loads(path.read_text(encoding="utf-8"))

    update(definition)

    path.write_text(
        json.dumps(definition),
        encoding="utf-8",
    )


def audit_files(root):
    return list(
        (root / "storage/operations/audits").rglob("*.json")
    )


def test_complete_audited_pipeline(spark, audit_project):
    result = run_pipeline(
        spark,
        audit_project,
        correlation_id="audit-integration-test",
    )

    metadata = result["metadata"]
    operations = metadata["operations"]

    assert metadata["status"] == "success"
    assert metadata["operation_id"] is None

    assert [item["operation"] for item in operations] == [
        "read", "manipulate", "write"
    ]

    assert all(
        item["status"] == "success"
        for item in operations
    )

    operation_ids = {
        item["operation_id"]: item
        for item in operations
    }

    assert len(operation_ids) == 3

    for record in result["audits"]:
        context = record["execution"]

        for name in (
            "batch_id",
            "correlation_id",
            "execution_id",
        ):
            assert context[name] == metadata[name]

        operation = operation_ids[context["operation_id"]]

        assert operation["operation"] == record["operation"]
        assert operation["name"] == record["dataset"]

    assert result["metadata"]["status"] == "success"

    records = result["audits"]

    assert len(records) == 3

    assert [record["operation"] for record in records] == [
        "read",
        "manipulate",
        "write",
    ]

    expected = [
        (5, 1880, 310, 435, 376.0),
        (2, 855, 420, 435, 427.5),
        (2, 855, 420, 435, 427.5),
    ]

    names = [
        "record_count",
        "weight_sum",
        "weight_min",
        "weight_max",
        "weight_avg",
    ]

    for record, values in zip(records, expected):
        assert record["schema_version"] == 1

        assert record["execution"]["execution_id"] == (
            result["metadata"]["execution_id"]
        )

        assert record["execution"]["correlation_id"] == (
            "audit-integration-test"
        )

        for name, value in zip(names, values):
            assert record["metrics"][name]["value"] == value
            assert record["metrics"][name]["status"] == "available"

    assert records[0]["metrics"]["record_count"]["method"] == (
        "aggregation"
    )

    assert records[1]["metrics"]["record_count"]["method"] == (
        "aggregation"
    )

    assert records[2]["metrics"]["record_count"]["method"] == (
        "observation"
    )

    assert records[2]["metrics"]["destination_record_count"]["value"] == 2
    assert records[2]["metrics"]["destination_weight_sum"]["value"] == 855

    files = audit_files(audit_project)

    assert len(files) == 3

    persisted = {
        record["audit_id"]: record
        for record in (
            json.loads(path.read_text(encoding="utf-8"))
            for path in files
        )
    }

    assert persisted == {
        record["audit_id"]: record
        for record in records
    }

    destination = audit_project / "storage/silver/measurements"

    assert spark.read.parquet(str(destination)).count() == 2


def test_disabled_auditing(spark, audit_project):
    result = run_pipeline(
        spark,
        audit_project,
        audit_override={"enabled": False},
    )

    assert result["metadata"]["status"] == "success"
    assert result["audits"] == []
    assert audit_files(audit_project) == []

    destination = audit_project / "storage/silver/measurements"

    assert spark.read.parquet(str(destination)).count() == 2


def test_nonpersistent_auditing(spark, audit_project):
    result = run_pipeline(
        spark,
        audit_project,
        audit_override={"persistent": False},
    )

    assert len(result["audits"]) == 3
    assert audit_files(audit_project) == []


def test_operation_override(spark, audit_project):
    def update(definition):
        definition["in"]["measurements"]["audit"] = {
            "enabled": False,
        }

    update_definition(audit_project, update)

    result = run_pipeline(spark, audit_project)

    assert [
        record["operation"]
        for record in result["audits"]
    ] == ["manipulate", "write"]

    assert len(audit_files(audit_project)) == 2


def test_append_destination_counts(spark, audit_project):
    run_pipeline(spark, audit_project)

    def update(definition):
        definition["out"]["measurements"]["mode"] = "append"

    update_definition(audit_project, update)

    result = run_pipeline(spark, audit_project)

    metrics = result["audits"][-1]["metrics"]

    assert metrics["record_count"]["value"] == 2
    assert metrics["weight_sum"]["value"] == 855

    assert metrics["destination_record_count"]["value"] == 4
    assert metrics["destination_weight_sum"]["value"] == 1710

    assert len(audit_files(audit_project)) == 6


def test_ignore_existing_destination(spark, audit_project):
    run_pipeline(spark, audit_project)

    def update(definition):
        definition["out"]["measurements"]["mode"] = "ignore"

    update_definition(audit_project, update)

    result = run_pipeline(spark, audit_project)

    metrics = result["audits"][-1]["metrics"]

    assert metrics["record_count"]["value"] == 2
    assert metrics["record_count"]["method"] == "aggregation"

    assert metrics["destination_record_count"]["value"] == 2
    assert metrics["destination_weight_sum"]["value"] == 855


def test_multiple_destinations(spark, audit_project):
    def update(definition):
        definition["out"]["second_output"] = {
            **definition["out"]["measurements"],
            "location": "silver/second_output",
        }

    update_definition(audit_project, update)

    result = run_pipeline(spark, audit_project)

    writes = [
        record
        for record in result["audits"]
        if record["operation"] == "write"
    ]

    assert len(writes) == 2

    assert writes[0]["write_id"] != writes[1]["write_id"]

    assert all(
        record["metrics"]["record_count"]["value"] == 2
        for record in writes
    )

    assert len(audit_files(audit_project)) == 4


def test_invalid_metric_stops_processing(spark, audit_project):
    def update(definition):
        definition["in"]["measurements"]["audit"] = {
            "metrics": {
                "invalid_metric": "SUM(nonexistent_column)",
            },
        }

    update_definition(audit_project, update)

    from pyspark.errors import AnalysisException

    with pytest.raises(AnalysisException):
        run_pipeline(spark, audit_project)

    destination = audit_project / "storage/silver/measurements"

    assert not destination.exists()
    assert audit_files(audit_project) == []


def test_unsupported_observation_fallback(spark, audit_project):
    def update(definition):
        definition["out"]["measurements"]["audit"]["metrics"] = {
            "breed_count": "COUNT(DISTINCT breed)",
        }

    update_definition(audit_project, update)

    result = run_pipeline(spark, audit_project)

    metrics = result["audits"][-1]["metrics"]

    assert metrics["record_count"]["value"] == 2
    assert metrics["record_count"]["method"] == "aggregation"

    assert metrics["breed_count"]["value"] == 1
    assert metrics["breed_count"]["method"] == "aggregation"

    destination = audit_project / "storage/silver/measurements"

    assert spark.read.parquet(str(destination)).count() == 2


def test_invalid_write_metric_prevents_write(spark, audit_project):
    def update(definition):
        definition["out"]["measurements"]["audit"]["metrics"] = {
            "invalid_metric": "SUM(nonexistent_column)",
        }

    update_definition(audit_project, update)

    from pyspark.errors import AnalysisException

    with pytest.raises(AnalysisException):
        run_pipeline(spark, audit_project)

    destination = audit_project / "storage/silver/measurements"

    assert not destination.exists()
    assert len(audit_files(audit_project)) == 2


def test_audit_failure_after_successful_write(
    spark,
    audit_project,
    monkeypatch,
):
    from data_engineering_core import audit, write

    original_persist = audit.persist
    original_write = write.file

    error = OSError("Audit persistence failed")
    writes = []

    def failing_persist(configuration, record):
        if record["operation"] == "write":
            raise error

        return original_persist(configuration, record)

    def tracked_write(*args, **kwargs):
        writes.append(1)
        return original_write(*args, **kwargs)

    monkeypatch.setattr(audit, "persist", failing_persist)
    monkeypatch.setattr(write, "file", tracked_write)

    with pytest.raises(OSError) as caught:
        run_pipeline(spark, audit_project)

    assert caught.value is error
    assert len(writes) == 1

    destination = audit_project / "storage/silver/measurements"

    assert spark.read.parquet(str(destination)).count() == 2
    assert len(audit_files(audit_project)) == 2
