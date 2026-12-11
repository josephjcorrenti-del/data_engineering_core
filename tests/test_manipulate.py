########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Tests for reusable SQL manipulation.
#
########################################################################

"""Tests for reusable SQL manipulation operations."""

from unittest.mock import MagicMock, call

import pytest

from data_engineering_core import manipulate


@pytest.fixture
def spark():
    return MagicMock()


class TestSql:

    def test_execute_sql(self, spark):
        statement = "SELECT * FROM measurements"

        result = manipulate.sql(spark, statement)

        spark.sql.assert_called_once_with(statement)
        assert result is spark.sql.return_value

    def test_native_parameters(self, spark):
        statement = "SELECT * FROM measurements WHERE weight > :minimum"

        manipulate.sql(
            spark,
            statement,
            args={"minimum": 10},
        )

        spark.sql.assert_called_once_with(
            statement,
            args={"minimum": 10},
        )

    def test_sql_failure_propagates(self, spark):
        error = RuntimeError("SQL execution failed")
        spark.sql.side_effect = error

        with pytest.raises(RuntimeError) as caught:
            manipulate.sql(spark, "INVALID SQL")

        assert caught.value is error


class TestSqlFile:

    def test_execute_sql_file(self, spark, tmp_path):
        path = tmp_path / "transform.sql"
        statement = "SELECT * FROM measurements"
        path.write_text(statement, encoding="utf-8")

        result = manipulate.sql_file(spark, path)

        spark.sql.assert_called_once_with(statement)
        assert result is spark.sql.return_value

    def test_accept_string_path(self, spark, tmp_path):
        path = tmp_path / "transform.sql"
        path.write_text("SELECT 1", encoding="utf-8")

        manipulate.sql_file(spark, str(path))

        spark.sql.assert_called_once_with("SELECT 1")

    def test_preserve_multiline_sql(self, spark, tmp_path):
        path = tmp_path / "transform.sql"

        statement = (
            "-- Standardize measurements\n"
            "SELECT breed, weight\n"
            "FROM measurements\n"
            "WHERE weight > 0;\n"
        )

        path.write_text(statement, encoding="utf-8")

        manipulate.sql_file(spark, path)

        spark.sql.assert_called_once_with(statement)

    def test_utf8_default(self, spark, tmp_path):
        path = tmp_path / "transform.sql"
        statement = "SELECT 'café'"
        path.write_text(statement, encoding="utf-8")

        manipulate.sql_file(spark, path)

        spark.sql.assert_called_once_with(statement)

    def test_alternative_encoding(self, spark, tmp_path):
        path = tmp_path / "transform.sql"
        statement = "SELECT 'café'"
        path.write_text(statement, encoding="latin-1")

        manipulate.sql_file(
            spark,
            path,
            encoding="latin-1",
        )

        spark.sql.assert_called_once_with(statement)

    def test_native_parameters(self, spark, tmp_path):
        path = tmp_path / "transform.sql"
        path.write_text("SELECT :value", encoding="utf-8")

        manipulate.sql_file(
            spark,
            path,
            args={"value": 10},
        )

        spark.sql.assert_called_once_with(
            "SELECT :value",
            args={"value": 10},
        )

    def test_missing_file(self, spark, tmp_path):
        with pytest.raises(FileNotFoundError):
            manipulate.sql_file(
                spark,
                tmp_path / "missing.sql",
            )

        spark.sql.assert_not_called()


class TestConfiguredSteps:

    @pytest.fixture
    def configuration(self, tmp_path):
        directory = tmp_path / "sql" / "silver"
        directory.mkdir(parents=True)

        (directory / "standardize.sql").write_text(
            "SELECT * FROM measurements",
            encoding="utf-8",
        )

        (directory / "statistics.sql").write_text(
            "SELECT COUNT(*) FROM measurements_inter",
            encoding="utf-8",
        )

        return {
            "pipeline": {
                "manipulate": [
                    {
                        "sql": "sql/silver/standardize.sql",
                        "result": "measurements_inter",
                    },
                    {
                        "sql": "sql/silver/statistics.sql",
                        "result": "statistics_inter",
                    },
                ]
            }
        }

    def test_execute_ordered_steps(
        self, spark, configuration, tmp_path
    ):
        manipulate.steps(spark, configuration, tmp_path)

        assert spark.sql.call_args_list == [
            call("SELECT * FROM measurements"),
            call("SELECT COUNT(*) FROM measurements_inter"),
        ]

    def test_register_named_results(
        self, spark, configuration, tmp_path
    ):
        first = MagicMock()
        second = MagicMock()
        spark.sql.side_effect = [first, second]

        manipulate.steps(spark, configuration, tmp_path)

        first.createOrReplaceTempView.assert_called_once_with(
            "measurements_inter"
        )

        second.createOrReplaceTempView.assert_called_once_with(
            "statistics_inter"
        )

    def test_return_named_results(
        self, spark, configuration, tmp_path
    ):
        first = MagicMock()
        second = MagicMock()
        spark.sql.side_effect = [first, second]

        result = manipulate.steps(
            spark,
            configuration,
            tmp_path,
        )

        assert result == {
            "measurements_inter": first,
            "statistics_inter": second,
        }

    def test_preserve_input_datasets(
        self, spark, configuration, tmp_path
    ):
        original = MagicMock()
        datasets = {"measurements": original}

        result = manipulate.steps(
            spark,
            configuration,
            tmp_path,
            datasets,
        )

        assert result["measurements"] is original
        assert "measurements_inter" in result
        assert "statistics_inter" in result

        assert datasets == {"measurements": original}

    def test_unnamed_result(
        self, spark, configuration, tmp_path
    ):
        configuration["pipeline"]["manipulate"] = [
            {"sql": "sql/silver/standardize.sql"}
        ]

        result = manipulate.steps(
            spark,
            configuration,
            tmp_path,
        )

        spark.sql.assert_called_once()
        spark.sql.return_value.createOrReplaceTempView.assert_not_called()

        assert result == {}

    @pytest.mark.parametrize(
        "pipeline",
        [{}, {"manipulate": []}],
    )
    def test_no_steps(self, spark, tmp_path, pipeline):
        datasets = {"measurements": MagicMock()}

        result = manipulate.steps(
            spark,
            {"pipeline": pipeline},
            tmp_path,
            datasets,
        )

        assert result == datasets
        spark.sql.assert_not_called()

    def test_no_intermediate_persistence(
        self, spark, configuration, tmp_path
    ):
        dataframe = spark.sql.return_value

        manipulate.steps(spark, configuration, tmp_path)

        dataframe.write.save.assert_not_called()
        dataframe.write.saveAsTable.assert_not_called()

    def test_failure_stops_processing(
        self, spark, configuration, tmp_path
    ):
        error = RuntimeError("Transformation failed")
        spark.sql.side_effect = error

        with pytest.raises(RuntimeError) as caught:
            manipulate.steps(
                spark,
                configuration,
                tmp_path,
            )

        assert caught.value is error
        spark.sql.assert_called_once()

    def test_missing_sql_file_stops_processing(
        self, spark, configuration, tmp_path
    ):
        configuration["pipeline"]["manipulate"][0]["sql"] = (
            "sql/silver/missing.sql"
        )

        with pytest.raises(FileNotFoundError):
            manipulate.steps(
                spark,
                configuration,
                tmp_path,
            )

        spark.sql.assert_not_called()
