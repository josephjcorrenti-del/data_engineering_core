########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261228
# Description:         Tests for managed temporary view lifecycle.
#
########################################################################

"""Tests for managed temporary view lifecycle."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import MagicMock, call

from data_engineering_core import view


class TestManagedViewScope(TestCase):
    def setUp(self):
        self.spark = MagicMock()
        self.dataframe = MagicMock()
        self.dataframe.sparkSession = self.spark

    def test_registration_and_reverse_cleanup(self):
        with view.scope(self.spark):
            view.register(self.dataframe, "measurements")
            view.register(self.dataframe, "standardized")
            self.dataframe.createTempView.assert_has_calls([
                call("measurements"), call("standardized")
            ])
            self.dataframe.createOrReplaceTempView.assert_not_called()
            self.spark.catalog.dropTempView.assert_not_called()

        self.assertEqual(
            self.spark.catalog.dropTempView.call_args_list,
            [call("standardized"), call("measurements")],
        )

    def test_cleanup_on_processing_failure(self):
        original = ValueError("Processing failed")
        with self.assertRaises(ValueError) as caught:
            with view.scope(self.spark):
                view.register(self.dataframe, "measurements")
                raise original
        self.assertIs(caught.exception, original)
        self.spark.catalog.dropTempView.assert_called_once_with("measurements")

    def test_collision_does_not_drop_existing_view(self):
        collision = RuntimeError("View already exists")
        with self.assertRaises(RuntimeError) as caught:
            with view.scope(self.spark):
                view.register(self.dataframe, "owned")
                self.dataframe.createTempView.side_effect = collision
                view.register(self.dataframe, "caller_owned")

        self.assertIs(caught.exception, collision)
        self.spark.catalog.dropTempView.assert_called_once_with("owned")
        self.dataframe.createOrReplaceTempView.assert_not_called()

    def test_mismatched_dataframe_session_rejected(self):
        self.dataframe.sparkSession = MagicMock()
        with view.scope(self.spark):
            with self.assertRaises(ValueError):
                view.register(self.dataframe, "wrong_session")
        self.dataframe.createTempView.assert_not_called()
        self.spark.catalog.dropTempView.assert_not_called()

    def test_mismatched_processing_session_rejected(self):
        with view.scope(self.spark):
            view.validate_session(self.spark)
            with self.assertRaises(ValueError):
                view.validate_session(MagicMock())

    def test_sequential_scopes_can_reuse_logical_names(self):
        for _ in range(2):
            with view.scope(self.spark):
                view.register(self.dataframe, "measurements")

        self.assertEqual(
            self.spark.catalog.dropTempView.call_args_list,
            [call("measurements"), call("measurements")],
        )

    def test_nested_scope_rejected_without_affecting_outer_scope(self):
        with view.scope(self.spark):
            view.register(self.dataframe, "outer")
            with self.assertRaises(RuntimeError):
                with view.scope(self.spark):
                    pass
            self.spark.catalog.dropTempView.assert_not_called()
        self.spark.catalog.dropTempView.assert_called_once_with("outer")

    def test_cleanup_failure_preserves_processing_error_and_attempts_all(self):
        original = ValueError("Processing failed")
        self.spark.catalog.dropTempView.side_effect = [
            RuntimeError("Cleanup failed"), True
        ]

        with self.assertLogs("data_engineering_core.view", level="ERROR"):
            with self.assertRaises(ValueError) as caught:
                with view.scope(self.spark):
                    view.register(self.dataframe, "first")
                    view.register(self.dataframe, "second")
                    raise original

        self.assertIs(caught.exception, original)
        self.assertEqual(
            self.spark.catalog.dropTempView.call_args_list,
            [call("second"), call("first")],
        )

    def test_cleanup_failure_propagates_after_success_and_resets_scope(self):
        error = RuntimeError("Cleanup failed")
        self.spark.catalog.dropTempView.side_effect = [error, True]

        with self.assertLogs("data_engineering_core.view", level="ERROR"):
            with self.assertRaises(RuntimeError) as caught:
                with view.scope(self.spark):
                    view.register(self.dataframe, "first")
                    view.register(self.dataframe, "second")

        self.assertIs(caught.exception, error)
        self.assertEqual(
            self.spark.catalog.dropTempView.call_args_list,
            [call("second"), call("first")],
        )
        view.register(self.dataframe, "legacy")
        self.dataframe.createOrReplaceTempView.assert_called_once_with("legacy")

    def test_unscoped_registration_remains_caller_managed(self):
        view.validate_session(self.spark)
        view.register(self.dataframe, "measurements")
        self.dataframe.createOrReplaceTempView.assert_called_once_with(
            "measurements"
        )
        self.dataframe.createTempView.assert_not_called()
        self.spark.catalog.dropTempView.assert_not_called()

    def test_missing_view_at_cleanup_is_already_clean(self):
        self.spark.catalog.dropTempView.return_value = False
        with view.scope(self.spark):
            view.register(self.dataframe, "measurements")
        self.spark.catalog.dropTempView.assert_called_once_with(
            "measurements"
        )

    def test_cleanup_on_interrupt_preserves_original_exception(self):
        with self.assertRaises(KeyboardInterrupt):
            with view.scope(self.spark):
                view.register(self.dataframe, "measurements")
                raise KeyboardInterrupt()
        self.spark.catalog.dropTempView.assert_called_once_with(
            "measurements"
        )

    def test_configured_stages_reject_wrong_session_before_processing(self):
        from data_engineering_core import manipulate, pipeline, read

        other = MagicMock()
        with view.scope(self.spark):
            for process, args in (
                (pipeline.execute, (other, {}, ".")),
                (read.inputs, (other, {})),
                (manipulate.steps, (other, {}, ".")),
            ):
                with self.subTest(process=process.__name__):
                    with self.assertRaisesRegex(
                        ValueError, "Spark session does not match"
                    ):
                        process(*args)
        other.assert_not_called()
        self.spark.catalog.dropTempView.assert_not_called()


    def test_pipeline_execute_registers_all_owned_views(self):
        from data_engineering_core import pipeline

        incoming = MagicMock()
        intermediate = MagicMock()
        for dataframe in (incoming, intermediate):
            dataframe.sparkSession = self.spark

        self.spark.read.options.return_value.load.return_value = incoming
        self.spark.sql.return_value = intermediate
        config = {
            "environment": {
                "catalog": "sandbox",
                "storage_root": "/Volumes/sandbox",
            },
            "pipeline": {
                "in": {
                    "measurements": {
                        "type": "file",
                        "location": "raw/measurements.csv",
                        "format": "csv",
                    },
                },
                "manipulate": [
                    {"sql": "transform.sql", "result": "standardized"},
                ],
                "out": {
                    "standardized": {
                        "source": "standardized",
                        "type": "table",
                        "location": "silver.standardized",
                    },
                },
            },
        }
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "transform.sql").write_text(
                "SELECT * FROM measurements", encoding="utf-8"
            )
            with view.scope(self.spark):
                result = pipeline.execute(
                    self.spark, config, root,
                    datasets={"caller_dataset": self.dataframe},
                )
                self.assertIs(result["standardized"], intermediate)
                self.assertIs(result["measurements"], incoming)
                self.spark.catalog.dropTempView.assert_not_called()

        self.dataframe.createTempView.assert_called_once_with(
            "caller_dataset"
        )
        incoming.createTempView.assert_called_once_with("measurements")
        intermediate.createTempView.assert_called_once_with("standardized")
        intermediate.write.options.return_value.saveAsTable.assert_called_once_with(
            name="sandbox.silver.standardized",
            format="delta",
            mode="overwrite",
        )
        self.assertEqual(
            self.spark.catalog.dropTempView.call_args_list,
            [call("standardized"), call("measurements"), call("caller_dataset")],
        )
