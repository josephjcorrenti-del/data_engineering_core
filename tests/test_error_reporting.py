########################################################################
#
# Author:               jcorrenti
# Initialization Date:  20261215
# Description:          Tests for structured error reporting.
#
########################################################################

import json

from datetime import datetime
from unittest.mock import MagicMock
from uuid import UUID

import pytest

from data_engineering_core import error_reporting
from data_engineering_core import manipulate


@pytest.fixture
def metadata():
    return {
        "project": "test_project",
        "pipeline": "silver.test",
        "environment": "dev",
        "execution_id": "execution-001",
        "correlation_id": "correlation-001",
        "status": "failed",
    }


@pytest.fixture
def config(tmp_path):
    return {
        "environment": {
            "storage_root": str(tmp_path),
            "operations": {
                "errors": "operations/errors",
            },
        },
    }


@pytest.fixture
def native_error():
    spark = MagicMock()

    error = RuntimeError("Sensitive exception contents")
    spark.sql.side_effect = error

    try:
        manipulate.sql(spark, "SELECT 1")
    except RuntimeError as caught:
        return caught

    raise AssertionError("Expected native exception")


class TestErrorRecord:

    def test_schema(self, metadata, native_error):
        record = error_reporting.create(
            metadata,
            error=native_error,
        )

        assert record["schema_version"] == 1
        assert UUID(record["error_id"])
        assert record["classification"] == "technical"
        assert record["operation"] == "manipulate.sql"
        assert record["execution"] == {
            **metadata,
            "operation_id": None,
        }
        assert record["exception"]["type"] == "RuntimeError"
        assert record["exception"]["stack_trace"]

    def test_utc_timestamp(self, metadata):
        record = error_reporting.create(metadata)

        timestamp = datetime.fromisoformat(
            record["timestamp"]
        )

        assert timestamp.utcoffset().total_seconds() == 0

    def test_unique_identifiers(self, metadata):
        first = error_reporting.create(metadata)
        second = error_reporting.create(metadata)

        assert first["error_id"] != second["error_id"]

    def test_metadata_snapshot(self, metadata):
        record = error_reporting.create(metadata)

        metadata["status"] = "success"

        assert record["execution"]["status"] == "failed"

    def test_sensitive_exception_message(
        self, metadata, native_error
    ):
        record = error_reporting.create(
            metadata,
            error=native_error,
        )

        assert (
            "Sensitive exception contents"
            not in json.dumps(record)
        )

    def test_explicit_operation(self, metadata, native_error):
        record = error_reporting.create(
            metadata,
            error=native_error,
            operation="silver.standardize",
        )

        assert record["operation"] == "silver.standardize"

    def test_data_quality_record(self, metadata):
        record = error_reporting.create(
            metadata,
            classification="data_quality",
            operation="validate.measurements",
            message="Invalid measurement count",
            details={"invalid_count": 5},
        )

        assert record["classification"] == "data_quality"
        assert record["exception"] is None
        assert record["details"]["invalid_count"] == 5

    def test_no_traceback(self, metadata):
        record = error_reporting.create(
            metadata,
            error=ValueError("Example"),
        )

        assert record["operation"] is None
        assert record["exception"]["stack_trace"] == []


class TestPersistence:

    def test_error_path(self, config, metadata):
        record = error_reporting.create(metadata)

        path = error_reporting.error_path(config, record)

        date = datetime.fromisoformat(
            record["timestamp"]
        ).strftime("%Y%m%d")

        assert path.parent.name == date
        assert path.name == (
            f'execution-001_{record["error_id"]}.json'
        )

    def test_persist(self, config, metadata):
        record = error_reporting.create(metadata)

        path = error_reporting.persist(config, record)

        assert json.loads(
            path.read_text(encoding="utf-8")
        ) == record

    def test_no_overwrite(self, config, metadata):
        record = error_reporting.create(metadata)

        error_reporting.persist(config, record)

        with pytest.raises(FileExistsError):
            error_reporting.persist(config, record)

    def test_report_persists(self, config, metadata):
        record = error_reporting.report(config, metadata)

        path = error_reporting.error_path(config, record)

        assert path.is_file()

    def test_report_without_storage(self, metadata):
        record = error_reporting.report({}, metadata)

        assert record["execution"] == {
            **metadata,
            "operation_id": None,
        }

    def test_invalid_json_does_not_create_file(
        self, config, metadata
    ):
        record = error_reporting.create(
            metadata,
            details={"invalid": object()},
        )

        path = error_reporting.error_path(config, record)

        with pytest.raises(TypeError):
            error_reporting.persist(config, record)

        assert not path.exists()


class TestFailureProtection:

    def test_secondary_failure(
        self, config, metadata, native_error, monkeypatch
    ):
        def fail(*args, **kwargs):
            raise OSError("Storage unavailable")

        monkeypatch.setattr(error_reporting, "persist", fail)

        with pytest.raises(RuntimeError) as caught:
            try:
                raise native_error
            except RuntimeError as error:
                error_reporting.report_failure(
                    config,
                    metadata,
                    error,
                )
                raise

        assert caught.value is native_error

    def test_secondary_logging_failure(
        self, config, metadata, native_error, monkeypatch
    ):
        def fail(*args, **kwargs):
            raise OSError("Unavailable")

        monkeypatch.setattr(error_reporting, "persist", fail)
        monkeypatch.setattr(
            error_reporting.logger,
            "error",
            fail,
        )

        with pytest.raises(RuntimeError) as caught:
            try:
                raise native_error
            except RuntimeError as error:
                error_reporting.report_failure(
                    config,
                    metadata,
                    error,
                )
                raise

        assert caught.value is native_error
