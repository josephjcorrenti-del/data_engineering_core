########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261208
# Description:         Tests for reusable data reading functionality.
#
########################################################################

"""Tests for reusable read operations."""

import json
from unittest.mock import MagicMock

import pytest

from data_engineering_core import read


class TestJsonAsDict:

    def test_read_json_object(self, tmp_path):
        path = tmp_path / "data.json"
        path.write_text('{"name": "pigeon"}', encoding="utf-8")

        assert read.json_as_dict(path) == {"name": "pigeon"}

    def test_accept_string_path(self, tmp_path):
        path = tmp_path / "data.json"
        path.write_text('{}', encoding="utf-8")

        assert read.json_as_dict(str(path)) == {}

    def test_read_utf8_by_default(self, tmp_path):
        path = tmp_path / "data.json"
        path.write_text('{"name": "café"}', encoding="utf-8")

        assert read.json_as_dict(path) == {"name": "café"}

    def test_read_alternative_encoding(self, tmp_path):
        path = tmp_path / "data.json"
        path.write_text('{"name": "café"}', encoding="latin-1")

        assert read.json_as_dict(
            path, encoding="latin-1"
        ) == {"name": "café"}

    def test_missing_file(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            read.json_as_dict(tmp_path / "missing.json")

    def test_malformed_json(self, tmp_path):
        path = tmp_path / "data.json"
        path.write_text('{"name":', encoding="utf-8")

        with pytest.raises(json.JSONDecodeError):
            read.json_as_dict(path)

    @pytest.mark.parametrize(
        "content",
        ["[]", '"pigeon"', "123", "true", "null"],
    )
    def test_reject_non_object_json(self, tmp_path, content):
        path = tmp_path / "data.json"
        path.write_text(content, encoding="utf-8")

        with pytest.raises(ValueError, match="Expected a JSON object"):
            read.json_as_dict(path)


@pytest.fixture
def spark():
    session = MagicMock()
    session.read.options.return_value = session.read
    return session


class TestSparkFile:

    def test_read_file(self, spark):
        result = read.file(spark, "/data/file.csv", "csv")

        spark.read.load.assert_called_once_with(
            path="/data/file.csv",
            format="csv",
        )
        assert result is spark.read.load.return_value

    def test_native_parameters(self, spark):
        read.file(
            spark,
            "/data/file.csv",
            "csv",
            schema="name STRING, weight DOUBLE",
        )

        spark.read.load.assert_called_once_with(
            path="/data/file.csv",
            format="csv",
            schema="name STRING, weight DOUBLE",
        )

    def test_native_options(self, spark):
        read.file(
            spark,
            "/data/file.csv",
            "csv",
            options={
                "header": True,
                "inferSchema": False,
            },
        )

        spark.read.options.assert_called_once_with(
            header=True,
            inferSchema=False,
        )

    def test_unregistered_format(self, spark):
        read.file(spark, "/data/file.avro", "avro")

        spark.read.load.assert_called_once_with(
            path="/data/file.avro",
            format="avro",
        )

    @pytest.mark.parametrize(
        ("reader", "data_format"),
        [
            (read.csv, "csv"),
            (read.json, "json"),
            (read.parquet, "parquet"),
            (read.delta, "delta"),
        ],
    )
    def test_format_readers(self, spark, reader, data_format):
        result = reader(spark, "/data/file", compression="gzip")

        spark.read.load.assert_called_once_with(
            path="/data/file",
            format=data_format,
            compression="gzip",
        )
        assert result is spark.read.load.return_value

    def test_read_failure_propagates(self, spark):
        error = RuntimeError("Spark read failed")
        spark.read.load.side_effect = error

        with pytest.raises(RuntimeError) as caught:
            read.file(spark, "/data/file.csv", "csv")

        assert caught.value is error


class TestSparkTable:

    def test_read_table(self, spark):
        result = read.table(spark, "sandbox.bronze.breeds")

        spark.read.table.assert_called_once_with(
            "sandbox.bronze.breeds"
        )
        assert result is spark.read.table.return_value

    def test_table_options(self, spark):
        read.table(
            spark,
            "sandbox.bronze.breeds",
            options={"versionAsOf": 5},
        )

        spark.read.options.assert_called_once_with(versionAsOf=5)

    def test_table_parameter_precedence(self, spark):
        read.table(
            spark,
            "sandbox.bronze.breeds",
            options={"versionAsOf": 5},
            versionAsOf=6,
        )

        spark.read.options.assert_called_once_with(versionAsOf=6)

    def test_table_failure_propagates(self, spark):
        error = RuntimeError("Table read failed")
        spark.read.table.side_effect = error

        with pytest.raises(RuntimeError) as caught:
            read.table(spark, "sandbox.bronze.breeds")

        assert caught.value is error


class TestConfiguredInputs:

    @pytest.fixture
    def configuration(self):
        return {
            "environment": {
                "catalog": "sandbox",
                "storage_root": "/Volumes/sandbox",
            },
            "pipeline": {
                "in": {
                    "measurements": {
                        "type": "file",
                        "location": "bronze/source_files/data.csv",
                        "format": "csv",
                        "schema": "name STRING, weight DOUBLE",
                        "options": {"header": True},
                        "audit": {"enabled": True},
                    },
                    "breeds": {
                        "type": "table",
                        "location": "bronze.breeds",
                        "audit": {"enabled": True},
                    },
                }
            },
        }

    def test_configured_file_read(self, spark, configuration):
        read.inputs(spark, configuration)

        spark.read.load.assert_called_once_with(
            path="/Volumes/sandbox/bronze/source_files/data.csv",
            format="csv",
            schema="name STRING, weight DOUBLE",
        )

    def test_configured_table_read(self, spark, configuration):
        read.inputs(spark, configuration)

        spark.read.table.assert_called_once_with(
            "sandbox.bronze.breeds"
        )

    def test_configured_options(self, spark, configuration):
        read.inputs(spark, configuration)

        spark.read.options.assert_any_call(header=True)

    def test_named_temporary_views(self, spark, configuration):
        read.inputs(spark, configuration)

        spark.read.load.return_value.createOrReplaceTempView\
            .assert_called_once_with("measurements")

        spark.read.table.return_value.createOrReplaceTempView\
            .assert_called_once_with("breeds")

    def test_return_named_datasets(self, spark, configuration):
        result = read.inputs(spark, configuration)

        assert result == {
            "measurements": spark.read.load.return_value,
            "breeds": spark.read.table.return_value,
        }

    @pytest.mark.parametrize("pipeline", [{}, {"in": {}}])
    def test_no_inputs(self, spark, pipeline):
        configuration = {
            "environment": {},
            "pipeline": pipeline,
        }

        assert read.inputs(spark, configuration) == {}

        spark.read.load.assert_not_called()
        spark.read.table.assert_not_called()

    def test_read_failure_stops_processing(
        self, spark, configuration
    ):
        error = RuntimeError("Read failed")
        spark.read.load.side_effect = error

        with pytest.raises(RuntimeError) as caught:
            read.inputs(spark, configuration)

        assert caught.value is error
        spark.read.table.assert_not_called()
