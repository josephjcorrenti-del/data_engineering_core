########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261229
# Description:         Tests for configured local path boundaries.
#
########################################################################

"""Verify local configuration paths remain within their owning directories."""

import io
import json
import unittest

from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from data_engineering_core import manipulate, pipeline


class TestConfiguredPaths(unittest.TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name).resolve()
        self.root = self.base / "project"
        self.project_path = self.root / "config/project.json"
        self.pipeline_directory = self.root / "config/pipelines"
        self.environment_directory = self.root / "config/environments"
        self.sql_directory = self.root / "sql"
        self.sql_directory.mkdir(parents=True)
        self.project = {
            "name": "path_test",
            "directories": {
                "environments": "config/environments",
                "pipelines": "config/pipelines",
                "sql": "sql",
            },
        }
        self.environment = {
            "catalog": "sandbox",
            "storage_root": str(self.root),
            "operations": {"errors": "operations/errors"},
        }
        self.definition = {
            "name": "example",
            "in": {
                "source": {
                    "type": "file",
                    "location": "source.csv",
                    "format": "csv",
                },
            },
        }
        self._write(self.project_path, self.project)
        self._write(self.environment_directory / "dev.json", self.environment)
        self._write(self.pipeline_directory / "example.json", self.definition)
        self.console = redirect_stderr(io.StringIO())
        self.console.__enter__()
        self.addCleanup(self.console.__exit__, None, None, None)

    @staticmethod
    def _write(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    def _symlink(self, path, target, *, directory=False):
        try:
            path.symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links unavailable on this system")

    def _prepare(
        self, filename="example.json", *, project_config="config/project.json"
    ):
        return pipeline.prepare(
            self.root, project_config, "dev", filename
        )

    def test_valid_nested_pipeline_configuration(self):
        self._write(self.pipeline_directory / "nested/example.json", self.definition)
        result = self._prepare("nested/example.json")
        self.assertEqual(result["pipeline"]["name"], "example")

    def test_absolute_project_path_inside_project_is_accepted(self):
        result = self._prepare(project_config=self.project_path)
        self.assertEqual(result["project"]["name"], "path_test")

    def test_absolute_pipeline_path_inside_directory_is_accepted(self):
        result = self._prepare(self.pipeline_directory / "example.json")
        self.assertEqual(result["pipeline"]["name"], "example")

    def test_reject_absolute_pipeline_path_outside_directory(self):
        outside = self.root / "config/outside.json"
        self._write(outside, self.definition)
        with self.assertRaisesRegex(ValueError, "Pipeline configuration"):
            self._prepare(outside)

    def test_reject_relative_pipeline_path_outside_directory(self):
        self._write(self.root / "config/outside.json", self.definition)
        with self.assertRaisesRegex(ValueError, "Pipeline configuration"):
            self._prepare("../outside.json")

    def test_reject_project_configuration_outside_project(self):
        outside = self.base / "outside.json"
        self._write(outside, self.project)
        with self.assertRaisesRegex(ValueError, "Project configuration"):
            self._prepare(project_config=outside)

    def test_reject_project_configuration_symlink_outside_project(self):
        outside = self.base / "external_project.json"
        self._write(outside, self.project)
        self._symlink(self.root / "config/external_project.json", outside)
        with self.assertRaisesRegex(ValueError, "Project configuration"):
            self._prepare(project_config="config/external_project.json")

    def test_reject_pipeline_file_symlink_outside_directory(self):
        outside = self.root / "config/outside.json"
        self._write(outside, self.definition)
        self._symlink(self.pipeline_directory / "outside.json", outside)
        with self.assertRaisesRegex(ValueError, "Pipeline configuration"):
            self._prepare("outside.json")

    def test_reject_pipeline_directory_symlink_outside_project(self):
        outside = self.base / "external_pipelines"
        self._write(outside / "example.json", self.definition)
        link = self.root / "external_pipelines"
        self._symlink(link, outside, directory=True)
        self.project["directories"]["pipelines"] = "external_pipelines"
        self._write(self.project_path, self.project)
        with self.assertRaisesRegex(ValueError, "Pipeline configuration directory"):
            self._prepare()

    def test_reject_environment_directory_symlink_outside_project(self):
        outside = self.base / "external_environments"
        self._write(outside / "dev.json", self.environment)
        link = self.root / "external_environments"
        self._symlink(link, outside, directory=True)
        self.project["directories"]["environments"] = "external_environments"
        self._write(self.project_path, self.project)
        with self.assertRaisesRegex(ValueError, "Environment configuration directory"):
            self._prepare()

    def test_allow_link_inside_pipeline_directory(self):
        self._symlink(
            self.pipeline_directory / "alias.json",
            self.pipeline_directory / "example.json",
        )
        self.assertEqual(self._prepare("alias.json")["pipeline"]["name"], "example")

    def test_reject_configured_sql_directory_outside_project(self):
        outside = self.base / "external_sql"
        outside.mkdir()
        self._symlink(self.root / "external_sql", outside, directory=True)
        self.project["directories"]["sql"] = "external_sql"
        self._write(self.project_path, self.project)
        with self.assertRaisesRegex(ValueError, "SQL directory"):
            self._prepare()

    def test_reject_sql_symlink_before_pipeline_processing(self):
        outside = self.base / "external.sql"
        outside.write_text("SELECT 1", encoding="utf-8")
        self._symlink(self.sql_directory / "external.sql", outside)
        self.definition["manipulate"] = [
            {"sql": "sql/external.sql", "result": "standardized"}
        ]
        self._write(self.pipeline_directory / "example.json", self.definition)
        with (
            patch.object(pipeline.execution, "version", return_value="0.1.0"),
            patch.object(pipeline, "execute") as execute,
            self.assertRaisesRegex(ValueError, "SQL file"),
        ):
            pipeline.run(
                MagicMock(), self.root, "config/project.json",
                "dev", "example.json",
            )
        execute.assert_not_called()
        records = list((self.root / "operations/errors").rglob("*.json"))
        self.assertEqual(len(records), 1)
        self.assertEqual(
            json.loads(records[0].read_text())["execution"]["status"],
            "failed",
        )

    def test_independent_configured_steps_recheck_path_on_use(self):
        outside = self.base / "external.sql"
        outside.write_text("SELECT 1", encoding="utf-8")
        (self.sql_directory / "step.sql").write_text("SELECT 2", encoding="utf-8")
        self.definition["manipulate"] = [
            {"sql": "sql/step.sql", "result": "standardized"}
        ]
        self._write(self.pipeline_directory / "example.json", self.definition)
        config = self._prepare()
        (self.sql_directory / "step.sql").unlink()
        self._symlink(self.sql_directory / "step.sql", outside)
        spark = MagicMock()
        with self.assertRaisesRegex(ValueError, "SQL file"):
            manipulate.steps(spark, config, self.root)
        spark.sql.assert_not_called()

    def test_independent_sql_file_api_remains_unrestricted(self):
        outside = self.base / "external.sql"
        outside.write_text("SELECT 1", encoding="utf-8")
        spark = MagicMock()
        manipulate.sql_file(spark, outside)
        spark.sql.assert_called_once_with("SELECT 1")


if __name__ == "__main__":
    unittest.main()
