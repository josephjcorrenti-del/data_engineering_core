########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Tests for reusable data persistence functionality.
#
########################################################################

"""Tests for reusable write operations."""

from unittest.mock import MagicMock

import pytest

from data_engineering_core import write


@pytest.fixture
def dataframe():
    result = MagicMock()
    result.write.options.return_value = result.write
    return result


class TestSparkFile:

    def test_write_file(self, dataframe):
        write.file(dataframe, "/data/file.csv", "csv")

        dataframe.write.save.assert_called_once_with(
            path="/data/file.csv",
            format="csv",
            mode="overwrite",
        )

    @pytest.mark.parametrize(
        "mode",
        ["overwrite", "append", "ignore", "error", "errorifexists"],
    )
    def test_native_modes(self, dataframe, mode):
        write.file(
            dataframe,
            "/data/file",
            "parquet",
            mode=mode,
        )

        dataframe.write.save.assert_called_once_with(
            path="/data/file",
            format="parquet",
            mode=mode,
        )

    def test_native_partitioning(self, dataframe):
        write.file(
            dataframe,
            "/data/file",
            "parquet",
            partitionBy=["year", "month"],
        )

        dataframe.write.save.assert_called_once_with(
            path="/data/file",
            format="parquet",
            mode="overwrite",
            partitionBy=["year", "month"],
        )

    def test_native_options(self, dataframe):
        write.file(
            dataframe,
            "/data/file",
            "parquet",
            options={"compression": "snappy"},
        )

        dataframe.write.options.assert_called_once_with(
            compression="snappy"
        )

    def test_unregistered_format(self, dataframe):
        write.file(dataframe, "/data/file", "avro")

        dataframe.write.save.assert_called_once_with(
            path="/data/file",
            format="avro",
            mode="overwrite",
        )

    @pytest.mark.parametrize(
        ("writer", "data_format"),
        [
            (write.csv, "csv"),
            (write.json, "json"),
            (write.parquet, "parquet"),
            (write.delta, "delta"),
        ],
    )
    def test_format_writers(self, dataframe, writer, data_format):
        writer(dataframe, "/data/file", mode="append")

        dataframe.write.save.assert_called_once_with(
            path="/data/file",
            format=data_format,
            mode="append",
        )

    def test_write_failure_propagates(self, dataframe):
        error = RuntimeError("Spark write failed")
        dataframe.write.save.side_effect = error

        with pytest.raises(RuntimeError) as caught:
            write.file(dataframe, "/data/file", "csv")

        assert caught.value is error


class TestSparkTable:

    def test_default_table_write(self, dataframe):
        write.table(dataframe, "sandbox.silver.measurements")

        dataframe.write.saveAsTable.assert_called_once_with(
            name="sandbox.silver.measurements",
            format="delta",
            mode="overwrite",
        )

    def test_native_mode(self, dataframe):
        write.table(
            dataframe,
            "sandbox.silver.measurements",
            mode="append",
        )

        dataframe.write.saveAsTable.assert_called_once_with(
            name="sandbox.silver.measurements",
            format="delta",
            mode="append",
        )

    def test_native_partitioning(self, dataframe):
        write.table(
            dataframe,
            "sandbox.silver.measurements",
            partitionBy=["year", "breed"],
        )

        dataframe.write.saveAsTable.assert_called_once_with(
            name="sandbox.silver.measurements",
            format="delta",
            mode="overwrite",
            partitionBy=["year", "breed"],
        )

    @pytest.mark.parametrize(
        "option",
        ["overwriteSchema", "mergeSchema"],
    )
    def test_explicit_schema_options(self, dataframe, option):
        write.table(
            dataframe,
            "sandbox.silver.measurements",
            options={option: True},
        )

        dataframe.write.options.assert_called_once_with(
            **{option: True}
        )

    def test_no_implicit_schema_options(self, dataframe):
        write.table(dataframe, "sandbox.silver.measurements")

        dataframe.write.options.assert_called_once_with()

    def test_table_failure_propagates(self, dataframe):
        error = RuntimeError("Table write failed")
        dataframe.write.saveAsTable.side_effect = error

        with pytest.raises(RuntimeError) as caught:
            write.table(
                dataframe,
                "sandbox.silver.measurements",
            )

        assert caught.value is error


class TestConfiguredOutputs:

    @pytest.fixture
    def datasets(self, dataframe):
        second = MagicMock()
        second.write.options.return_value = second.write

        return {
            "measurements_inter": dataframe,
            "breeds_inter": second,
        }

    @pytest.fixture
    def configuration(self):
        return {
            "environment": {
                "catalog": "sandbox",
                "storage_root": "/Volumes/sandbox",
            },
            "pipeline": {
                "out": {
                    "measurement_export": {
                        "source": "measurements_inter",
                        "type": "file",
                        "location": "silver/exports/data",
                        "format": "parquet",
                        "mode": "overwrite",
                        "partitionBy": ["year"],
                        "options": {"compression": "snappy"},
                        "audit": {"enabled": True},
                    },
                    "breeds": {
                        "source": "breeds_inter",
                        "type": "table",
                        "location": "silver.breeds",
                        "format": "delta",
                        "mode": "append",
                        "audit": {"enabled": True},
                    },
                }
            },
        }

    def test_configured_file_write(self, datasets, configuration):
        write.outputs(datasets, configuration)

        datasets["measurements_inter"].write.save\
            .assert_called_once_with(
                path="/Volumes/sandbox/silver/exports/data",
                format="parquet",
                mode="overwrite",
                partitionBy=["year"],
            )

    def test_configured_table_write(self, datasets, configuration):
        write.outputs(datasets, configuration)

        datasets["breeds_inter"].write.saveAsTable\
            .assert_called_once_with(
                name="sandbox.silver.breeds",
                format="delta",
                mode="append",
            )

    def test_configured_options(self, datasets, configuration):
        write.outputs(datasets, configuration)

        datasets["measurements_inter"].write.options\
            .assert_called_once_with(compression="snappy")

    @pytest.mark.parametrize("pipeline", [{}, {"out": {}}])
    def test_no_outputs(self, datasets, pipeline):
        write.outputs(
            datasets,
            {
                "environment": {},
                "pipeline": pipeline,
            },
        )

        for dataframe in datasets.values():
            dataframe.write.save.assert_not_called()
            dataframe.write.saveAsTable.assert_not_called()

    def test_missing_source(self, configuration):
        with pytest.raises(KeyError, match="measurements_inter"):
            write.outputs({}, configuration)

    def test_write_failure_stops_processing(
        self, datasets, configuration
    ):
        error = RuntimeError("Write failed")

        datasets["measurements_inter"].write.save.side_effect = error

        with pytest.raises(RuntimeError) as caught:
            write.outputs(datasets, configuration)

        assert caught.value is error

        datasets["breeds_inter"].write.saveAsTable\
            .assert_not_called()

    def test_case_insensitive_source(self, datasets, configuration):
        configuration["pipeline"]["out"]["measurement_export"][
            "source"
        ] = "MEASUREMENTS_INTER"

        write.outputs(datasets, configuration)

        datasets["measurements_inter"].write.save\
            .assert_called_once()
