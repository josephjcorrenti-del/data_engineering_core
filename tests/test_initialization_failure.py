########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261229
# Description:         Tests for failures before execution initialization.
#
########################################################################

"""Verify early pipeline failures and preservation of native exceptions."""

import io
import json
import unittest

from contextlib import redirect_stderr
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch
from uuid import UUID

from data_engineering_core import error_reporting, pipeline


class TestInitializationFailure(unittest.TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.project_path = self.root / "config/project.json"
        self.environment_path = self.root / "config/environments/dev.json"
        self.environment = {
            "catalog": "sandbox",
            "storage_root": str(self.root),
            "operations": {
                "errors": "operations/errors",
                "executions": "operations/executions",
                "logs": "operations/logs",
            },
            "logging": {"persistent": True},
        }
        self._write(self.project_path, {
            "name": "test_project",
            "directories": {
                "environments": "config/environments",
                "pipelines": "config/pipelines",
                "sql": "sql",
            },
        })
        self._write(self.environment_path, self.environment)

    @staticmethod
    def _write(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    def _fail(self, environment="dev", **identifiers):
        # Fail within the real execution.start, not merely prepare.
        error = PackageNotFoundError("sensitive package details")
        console = io.StringIO()

        with (
            patch.object(pipeline.execution, "version", side_effect=error),
            patch.object(pipeline, "execute") as execute,
            patch.object(pipeline, "prepare") as prepare,
            redirect_stderr(console),
        ):
            with self.assertRaises(PackageNotFoundError) as caught:
                pipeline.run(
                    MagicMock(),
                    self.root,
                    "config/project.json",
                    environment,
                    "not_required.json",
                    **identifiers,
                )

            self.assertIs(caught.exception, error)
            execute.assert_not_called()
            prepare.assert_not_called()

        self.assertFalse(list(
            (self.root / "operations/executions").rglob("*.json")
        ))
        self.assertFalse(list(
            (self.root / "operations/logs").rglob("*.jsonl")
        ))
        return console.getvalue()

    def _errors(self):
        return list((self.root / "operations/errors").rglob("*.json"))

    def test_initialization_failure_persists_incident(self):
        console = self._fail(
            batch_id="batch-001",
            correlation_id="source-001",
            project_git_commit="project-commit",
            core_git_commit="core-commit",
        )
        files = self._errors()
        self.assertEqual(len(files), 1)
        raw = files[0].read_text(encoding="utf-8")
        record = json.loads(raw)

        self.assertEqual(record["schema_version"], 1)
        self.assertEqual(record["classification"], "technical")
        self.assertEqual(record["operation"], "execution.start")
        self.assertEqual(record["exception"]["type"], "PackageNotFoundError")
        self.assertTrue(record["exception"]["stack_trace"])
        self.assertNotIn("sensitive package details", raw)
        self.assertTrue(UUID(record["error_id"]))
        self.assertEqual(
            files[0].name, f'uninitialized_{record["error_id"]}.json'
        )
        self.assertEqual(record["execution"], {
            "project": "test_project",
            "pipeline": None,
            "environment": "dev",
            "execution_id": None,
            "batch_id": "batch-001",
            "correlation_id": "source-001",
            "operation_id": None,
            "start_time": None,
            "end_time": None,
            "status": "failed",
            "core_version": None,
            "project_git_commit": "project-commit",
            "core_git_commit": "core-commit",
        })
        records = [json.loads(line) for line in console.splitlines()]
        failed = [
            item for item in records
            if item.get("operation") == "execution.start"
            and item.get("status") == "failed"
        ]
        self.assertEqual(len(failed), 1)
        self.assertIsNone(failed[0]["execution_id"])
        self.assertEqual(failed[0]["batch_id"], "batch-001")

    def test_missing_caller_identifiers_remain_null(self):
        self._fail()
        record = json.loads(self._errors()[0].read_text())
        for name in ("batch_id", "correlation_id", "execution_id"):
            self.assertIsNone(record["execution"][name])

    def test_no_error_storage(self):
        del self.environment["operations"]["errors"]
        self._write(self.environment_path, self.environment)
        self._fail()
        self.assertFalse(self._errors())

    def test_unknown_environment_does_not_use_dev_storage(self):
        self._fail(environment="unknown")
        self.assertFalse(self._errors())

    def test_missing_project_does_not_persist(self):
        self.project_path.unlink()
        self._fail()
        self.assertFalse(self._errors())

    def test_invalid_environment_is_not_used(self):
        self.environment["catalog"] = ""
        self._write(self.environment_path, self.environment)
        self._fail()
        self.assertFalse(self._errors())

    def test_error_storage_failure_preserves_initial_exception(self):
        with patch.object(
            error_reporting, "persist", side_effect=OSError("Unavailable")
        ) as persist:
            console = self._fail()
        persist.assert_called_once()
        self.assertIn("Structured error reporting failed", console)
        self.assertFalse(self._errors())

    def test_logging_failure_does_not_prevent_error_persistence(self):
        with patch.object(
            pipeline.application_logging, "configure",
            side_effect=OSError("Unavailable"),
        ):
            self._fail()
        self.assertEqual(len(self._errors()), 1)

    def test_preparation_failure_retains_execution_record(self):
        with (
            patch.object(pipeline.execution, "version", return_value="0.1.0"),
            redirect_stderr(io.StringIO()),
            self.assertRaises(FileNotFoundError),
        ):
            pipeline.run(
                MagicMock(), self.root, "config/project.json",
                "dev", "missing.json",
            )

        executions = list(
            (self.root / "operations/executions").rglob("*.json")
        )
        self.assertEqual(len(executions), 1)
        self.assertEqual(len(self._errors()), 1)
        metadata = json.loads(executions[0].read_text())
        record = json.loads(self._errors()[0].read_text())
        self.assertTrue(UUID(metadata["execution_id"]))
        self.assertEqual(metadata["status"], "failed")
        self.assertEqual(
            record["execution"]["execution_id"], metadata["execution_id"]
        )
        self.assertTrue(self._errors()[0].name.startswith(
            metadata["execution_id"] + "_"
        ))

    def test_normal_pipeline_execution_is_unchanged(self):
        self._write(self.root / "config/pipelines/read.json", {
            "name": "test.read",
            "in": {
                "source": {
                    "type": "file",
                    "location": "source.csv",
                    "format": "csv",
                },
            },
        })
        with (
            patch.object(pipeline.execution, "version", return_value="0.1.0"),
            patch.object(pipeline.read, "inputs", return_value={}) as read,
            redirect_stderr(io.StringIO()),
        ):
            result = pipeline.run(
                MagicMock(), self.root, "config/project.json",
                "dev", "read.json",
            )
        read.assert_called_once()
        self.assertEqual(result["metadata"]["status"], "success")
        self.assertTrue(UUID(result["metadata"]["execution_id"]))
        self.assertFalse(self._errors())

    def test_distinct_incidents_and_exclusive_creation(self):
        self._fail()
        self._fail()
        files = self._errors()
        self.assertEqual(len(files), 2)
        record = json.loads(files[0].read_text())
        with self.assertRaises(FileExistsError), redirect_stderr(io.StringIO()):
            error_reporting.persist({"environment": self.environment}, record)
        self.assertEqual(len(self._errors()), 2)


if __name__ == "__main__":
    unittest.main()
