########################################################################
#
# Author:               jcorrenti
# Initialization Date:  20261214
# Description:          Tests for application logging.
#
########################################################################

import inspect
import json
import logging

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier
from unittest.mock import MagicMock

import pytest

from data_engineering_core import application_logging as app
from data_engineering_core import read


logger = logging.getLogger("data_engineering_core.test")


@pytest.fixture
def metadata():
    return {
        "project": "test_project",
        "pipeline": "bronze.test",
        "environment": "dev",
        "execution_id": "execution-001",
        "correlation_id": "correlation-001",
        "start_time": "2026-12-14T12:00:00+00:00",
    }


@pytest.fixture
def config(tmp_path):
    return {
        "environment": {
            "storage_root": str(tmp_path),
            "operations": {"logs": "operations/logs"},
        },
        "logging": {
            "level": "INFO",
            "console": False,
            "persistent": True,
        },
    }


def records(config, metadata):
    return [
        json.loads(line)
        for line in app.log_path(
            config, metadata
        ).read_text(encoding="utf-8").splitlines()
    ]


class TestLevels:

    @pytest.mark.parametrize(
        ("name", "expected"),
        [
            ("INFO", logging.INFO),
            ("DEBUG", logging.DEBUG),
            ("WARNING", logging.WARNING),
            ("ERROR", logging.ERROR),
            ("CRITICAL", logging.CRITICAL),
            ("info", logging.INFO),
        ],
    )
    def test_valid_levels(self, name, expected):
        assert app.validate_level(name) == expected

    def test_invalid_level(self):
        with pytest.raises(ValueError):
            app.validate_level("UNKNOWN")


class TestSession:

    def test_console_default(self, capsys):
        with app.session({}):
            logger.info("Test message")

        record = json.loads(capsys.readouterr().err)
        assert record["message"] == "Test message"
        assert record["level"] == "INFO"

    def test_persistent_record(self, config, metadata):
        with app.session(config, metadata):
            logger.info("Persistent record")

        result = records(config, metadata)

        assert any(
            r.get("operation") == "location.file"
            and r["duration_ms"] >= 0
            for r in result
        )

        result = [
            r for r in result
            if r["logger"] == logger.name
        ]

        assert len(result) == 1
        assert result[0]["message"] == "Persistent record"
        assert result[0]["execution_id"] == "execution-001"
        assert result[0]["correlation_id"] == "correlation-001"

    def test_utc_timestamp(self, config, metadata):
        with app.session(config, metadata):
            logger.info("Test")

        timestamp = datetime.fromisoformat(
            records(config, metadata)[0]["timestamp"]
        )

        assert timestamp.utcoffset().total_seconds() == 0

    def test_log_filename(self, config, metadata):
        path = app.log_path(config, metadata)

        assert path.name == "execution-001.jsonl"
        assert path.parent.name == "20261214"

    def test_preparation_records(self, config, metadata):
        with app.session():
            logger.info("Preparation")
            app.configure(config, metadata)
            logger.info("Processing")

        result = records(config, metadata)

        assert [
            r["message"] for r in result
            if r["logger"] == logger.name
        ] == [
            "Preparation",
            "Processing",
        ]

        assert all(
            r["execution_id"] == "execution-001"
            for r in result
        )

    def test_hierarchical_levels(self, config, metadata):
        config["logging"]["levels"] = {
            "test": "DEBUG",
            "test.child": "ERROR",
        }

        child = logging.getLogger(
            "data_engineering_core.test.child"
        )

        with app.session(config, metadata):
            logger.debug("Included")
            child.info("Excluded")
            child.error("Error")

        assert [
            r["message"] for r in records(config, metadata)
            if r["logger"] in (logger.name, child.name)
        ] == ["Included", "Error"]

    def test_restores_logger(self, config, metadata):
        namespace = logging.getLogger("data_engineering_core")

        before = (
            namespace.level,
            namespace.propagate,
            list(namespace.handlers),
        )

        with app.session(config, metadata):
            logger.info("Test")

        after = (
            namespace.level,
            namespace.propagate,
            list(namespace.handlers),
        )

        assert after == before

    def test_root_logger_unchanged(self, config, metadata):
        root = logging.getLogger()
        before = (root.level, list(root.handlers))

        with app.session(config, metadata):
            logger.info("Test")

        assert (root.level, list(root.handlers)) == before

    def test_nested_sessions(self, config, metadata):
        second = {
            **metadata,
            "execution_id": "execution-002",
        }

        with app.session(config, metadata):
            logger.info("Outer start")

            with app.session(config, second):
                logger.info("Inner")

            logger.info("Outer end")

        assert [
            r["message"] for r in records(config, metadata)
            if r["logger"] == logger.name
        ] == ["Outer start", "Outer end"]

        assert [
            r["message"] for r in records(config, second)
            if r["logger"] == logger.name
        ] == ["Inner"]

        for current in (metadata, second):
            assert all(
                r["execution_id"] == current["execution_id"]
                for r in records(config, current)
            )

    def test_concurrent_sessions(self, config, metadata):
        barrier = Barrier(2)

        def execute(number):
            current = {
                **metadata,
                "execution_id": f"execution-{number}",
            }

            with app.session(config, current):
                barrier.wait(timeout=5)
                logger.info(f"Execution {number}")
                barrier.wait(timeout=5)

            return current

        with ThreadPoolExecutor(max_workers=2) as executor:
            executions = list(executor.map(execute, [1, 2]))

        for number, current in enumerate(executions, 1):
            result = records(config, current)

            assert all(
                r["execution_id"] == current["execution_id"]
                for r in result
            )

            result = [
                r for r in result
                if r["logger"] == logger.name
            ]

            assert len(result) == 1
            assert result[0]["message"] == f"Execution {number}"


class TestInstrumentation:

    def test_success_duration(self, config, metadata):
        spark = MagicMock()

        with app.session(config, metadata):
            result = read.file(spark, "test.csv", "csv")

        assert result is spark.read.options.return_value.load.return_value

        record = records(config, metadata)[-1]

        assert record["operation"] == "read.file"
        assert record["status"] == "success"
        assert record["duration_ms"] >= 0

    def test_failure_duration(self, config, metadata):
        spark = MagicMock()
        error = RuntimeError("Sensitive error contents")

        spark.read.options.return_value.load.side_effect = error

        with app.session(config, metadata):
            with pytest.raises(RuntimeError) as caught:
                read.file(spark, "test.csv", "csv")

        assert caught.value is error

        record = records(config, metadata)[-1]

        assert record["status"] == "failed"
        assert record["duration_ms"] >= 0
        assert record["exception"]["type"] == "RuntimeError"
        assert record["exception"]["stack_trace"]
        assert "Sensitive error contents" not in json.dumps(record)

    def test_parameter_capture_disabled(self, config, metadata):
        with app.session(config, metadata):
            read.file(MagicMock(), "test.csv", "csv")

        assert "parameters" not in records(config, metadata)[-1]

    def test_selected_parameters(self, config, metadata):
        config["logging"]["capture_parameters"] = True

        with app.session(config, metadata):
            read.file(
                MagicMock(),
                "test.csv",
                "csv",
                options={
                    "header": True,
                    "password": "secret-value",
                },
            )

        record = records(config, metadata)[-1]

        assert record["parameters"] == {
            "path": "test.csv",
            "format": "csv",
            "options.header": True,
        }

        assert "secret-value" not in json.dumps(record)

    def test_no_additional_spark_actions(self, config, metadata):
        spark = MagicMock()
        dataframe = spark.read.options.return_value.load.return_value

        with app.session(config, metadata):
            read.file(spark, "test.csv", "csv")

        assert dataframe.mock_calls == []

    def test_preserves_signature(self):
        signature = inspect.signature(read.file)

        assert "spark" in signature.parameters
        assert "path" in signature.parameters
        assert "format" in signature.parameters
        assert "options" in signature.parameters

    def test_logging_failure_preserves_exception(
        self, monkeypatch
    ):
        spark = MagicMock()
        error = RuntimeError("Original error")

        spark.read.options.return_value.load.side_effect = error

        def fail(*args, **kwargs):
            raise OSError("Logging failed")

        monkeypatch.setattr(
            logging.getLogger("data_engineering_core.read"),
            "log",
            fail,
        )

        with pytest.raises(RuntimeError) as caught:
            read.file(spark, "test.csv", "csv")

        assert caught.value is error


class TestParameterValues:

    def test_structured_values(self, tmp_path):
        def function(path, options):
            pass

        result = app._selected_parameters(
            inspect.signature(function),
            ("path", "options"),
            (
                tmp_path,
                {
                    "columns": ["id", "amount"],
                    "password": "secret-value",
                },
            ),
            {},
        )

        assert result == {
            "path": str(tmp_path),
            "options": {
                "columns": ["id", "amount"],
                "password": "[redacted]",
            },
        }

    def test_unsupported_objects(self):
        value = MagicMock()

        assert app._safe_value(value) == "[unsupported value]"
        assert value.mock_calls == []
