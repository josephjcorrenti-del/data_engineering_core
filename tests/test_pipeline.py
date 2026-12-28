########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261212
# Description:         Tests for pipeline preparation and execution.
#
########################################################################

import json
from itertools import product
from unittest.mock import MagicMock

import pytest

from data_engineering_core import pipeline


@pytest.fixture
def project_root(tmp_path):
    files = {
        "config/project.json": {
            "name": "pigeon_research",
            "directories": {
                "environments": "config/environments",
                "pipelines": "config/pipelines",
                "sql": "sql",
            },
            "defaults": {
                "read": {
                    "options": {"header": True},
                },
            },
        },
        "config/environments/dev.json": {
            "catalog": "sandbox",
            "storage_root": "/Volumes/sandbox",
        },
        "config/pipelines/ingest.json": {
            "name": "bronze.ingest",
            "in": {
                "measurements": {
                    "type": "file",
                    "location": "bronze/measurements.csv",
                    "format": "csv",
                },
            },
            "out": {
                "measurements": {
                    "source": "measurements",
                    "type": "table",
                    "location": "bronze.measurements",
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

    return tmp_path


@pytest.fixture
def prepared(project_root):
    return pipeline.prepare(
        project_root,
        "config/project.json",
        "dev",
        "ingest.json",
    )


@pytest.fixture
def stages(monkeypatch):
    calls = MagicMock()

    monkeypatch.setattr(
        pipeline.read, "inputs", calls.read
    )
    monkeypatch.setattr(
        pipeline.manipulate, "steps", calls.manipulate
    )
    monkeypatch.setattr(
        pipeline.write, "outputs", calls.write
    )
    monkeypatch.setattr(
        pipeline.view, "register", calls.register
    )

    calls.read.return_value = {}
    calls.manipulate.side_effect = (
        lambda spark, config, root, datasets, metadata=None, audit_records=None: datasets
    )

    return calls


class TestPrepare:

    def test_loads_and_resolves_configuration(self, prepared):
        assert prepared["project"]["name"] == "pigeon_research"
        assert prepared["environment"]["catalog"] == "sandbox"
        assert prepared["pipeline"]["name"] == "bronze.ingest"

    def test_applies_configuration_precedence(self, prepared):
        definition = prepared["pipeline"]["in"]["measurements"]

        assert definition["options"]["header"] is True

    def test_applies_write_defaults(self, prepared):
        definition = prepared["pipeline"]["out"]["measurements"]

        assert definition["format"] == "delta"
        assert definition["mode"] == "overwrite"

    def test_unknown_environment(self, project_root):
        with pytest.raises(ValueError, match="Unknown environment"):
            pipeline.prepare(
                project_root,
                "config/project.json",
                "unknown",
                "ingest.json",
            )

    def test_missing_pipeline_configuration(self, project_root):
        with pytest.raises(FileNotFoundError):
            pipeline.prepare(
                project_root,
                "config/project.json",
                "dev",
                "missing.json",
            )

    def test_empty_pipeline_is_rejected(self, project_root):
        path = project_root / "config/pipelines/ingest.json"
        path.write_text(
            json.dumps({"name": "empty"}),
            encoding="utf-8",
        )

        with pytest.raises(ValueError, match="processing operation"):
            pipeline.prepare(
                project_root,
                "config/project.json",
                "dev",
                "ingest.json",
            )

    def test_caller_provided_dataset(self, project_root):
        path = project_root / "config/pipelines/ingest.json"
        definition = json.loads(path.read_text(encoding="utf-8"))

        del definition["in"]

        path.write_text(
            json.dumps(definition),
            encoding="utf-8",
        )

        config = pipeline.prepare(
            project_root,
            "config/project.json",
            "dev",
            "ingest.json",
            available_datasets=["measurements"],
        )

        assert "in" not in config["pipeline"]

    def test_audit_override(self, project_root):
        config = pipeline.prepare(
            project_root,
            "config/project.json",
            "dev",
            "ingest.json",
            audit_override={"enabled": False},
        )

        assert config["audit"]["enabled"] is False


class TestExecute:

    @pytest.mark.parametrize(
        ("reading", "manipulation", "writing"),
        [
            combination
            for combination in product(
                (False, True), repeat=3
            )
            if any(combination)
        ],
    )
    def test_optional_processing_stages(
        self,
        stages,
        project_root,
        reading,
        manipulation,
        writing,
    ):
        processing = {"name": "test"}
        expected = []

        if reading:
            processing["in"] = {"input": {}}
            expected.append("read")

        if manipulation:
            processing["manipulate"] = [{"sql": "test.sql"}]
            expected.append("manipulate")

        if writing:
            processing["out"] = {"output": {}}
            expected.append("write")

        pipeline.execute(
            MagicMock(),
            {"pipeline": processing},
            project_root,
        )

        assert [
            call[0] for call in stages.mock_calls
        ] == expected

    def test_empty_sections_are_skipped(
        self, stages, project_root
    ):
        pipeline.execute(
            MagicMock(),
            {
                "pipeline": {
                    "name": "test",
                    "in": {},
                    "manipulate": [],
                    "out": {},
                },
            },
            project_root,
        )

        assert stages.mock_calls == []

    def test_datasets_flow_between_stages(
        self, stages, project_root
    ):
        spark = MagicMock()
        original = MagicMock()
        transformed = MagicMock()

        config = {
            "pipeline": {
                "in": {"input": {}},
                "manipulate": [{"sql": "test.sql"}],
                "out": {"output": {}},
            },
        }

        stages.read.return_value = {"input": original}

        stages.manipulate.side_effect = None
        stages.manipulate.return_value = {
            "input": original,
            "result": transformed,
        }

        results = pipeline.execute(
            spark, config, project_root
        )

        stages.manipulate.assert_called_once_with(
            spark,
            config,
            project_root,
            {"input": original},
            metadata=None,
            audit_records=None,
        )

        stages.write.assert_called_once_with(
            results,
            config,
            metadata=None,
            audit_records=None,
        )

        assert results["result"] is transformed

    def test_caller_datasets_are_registered_for_sql(
        self, stages, project_root
    ):
        dataframe = MagicMock()

        pipeline.execute(
            MagicMock(),
            {
                "pipeline": {
                    "manipulate": [{"sql": "test.sql"}],
                },
            },
            project_root,
            {"measurements": dataframe},
        )

        stages.register.assert_called_once_with(
            dataframe, "measurements"
        )

        assert stages.mock_calls[0][0] == "register"

    def test_write_only_does_not_register_views(
        self, stages, project_root
    ):
        dataframe = MagicMock()
        datasets = {"measurements": dataframe}

        config = {"pipeline": {"out": {"output": {}}}}

        results = pipeline.execute(
            MagicMock(),
            config,
            project_root,
            datasets,
        )

        stages.register.assert_not_called()
        stages.write.assert_called_once_with(
            datasets,
            config,
            metadata=None,
            audit_records=None,
        )

        assert results == datasets
        assert results is not datasets

    @pytest.mark.parametrize(
        ("failed_stage", "expected_calls"),
        [
            ("read", ["read"]),
            ("manipulate", ["read", "manipulate"]),
            ("write", ["read", "manipulate", "write"]),
        ],
    )
    def test_failure_stops_processing(
        self,
        stages,
        project_root,
        failed_stage,
        expected_calls,
    ):
        error = RuntimeError("Processing failed")
        getattr(stages, failed_stage).side_effect = error

        config = {
            "pipeline": {
                "in": {"input": {}},
                "manipulate": [{"sql": "test.sql"}],
                "out": {"output": {}},
            },
        }

        with pytest.raises(RuntimeError) as caught:
            pipeline.execute(
                MagicMock(), config, project_root
            )

        assert caught.value is error

        assert [
            call[0] for call in stages.mock_calls
        ] == expected_calls


class TestRun:

    def test_successful_pipeline(
        self, stages, project_root
    ):
        dataframe = MagicMock()
        stages.read.return_value = {
            "measurements": dataframe,
        }

        result = pipeline.run(
            MagicMock(),
            project_root,
            "config/project.json",
            "dev",
            "ingest.json",
        )

        assert result["metadata"]["status"] == "success"
        assert result["metadata"]["end_time"] is not None
        assert result["datasets"]["measurements"] is dataframe

    def test_execution_identifiers(
        self, stages, project_root
    ):
        result = pipeline.run(
            MagicMock(),
            project_root,
            "config/project.json",
            "dev",
            "ingest.json",
            correlation_id="research-001",
            project_git_commit="abc123",
            core_git_commit="def456",
        )

        metadata = result["metadata"]

        assert metadata["correlation_id"] == "research-001"
        assert metadata["project_git_commit"] == "abc123"
        assert metadata["core_git_commit"] == "def456"

    def test_invalid_configuration_prevents_processing(
        self, stages, project_root
    ):
        with pytest.raises(ValueError):
            pipeline.run(
                MagicMock(),
                project_root,
                "config/project.json",
                "unknown",
                "ingest.json",
            )

        assert stages.mock_calls == []

    def test_failed_execution(
        self, stages, project_root, monkeypatch
    ):
        error = RuntimeError("Write failed")
        stages.write.side_effect = error

        failure = MagicMock(
            wraps=pipeline.execution.failure
        )

        monkeypatch.setattr(
            pipeline.execution, "failure", failure
        )

        with pytest.raises(RuntimeError) as caught:
            pipeline.run(
                MagicMock(),
                project_root,
                "config/project.json",
                "dev",
                "ingest.json",
            )

        assert caught.value is error

        failure.assert_called_once()

        metadata = failure.call_args.args[0]

        assert metadata["status"] == "failed"
        assert metadata["end_time"] is not None


class TestPipelineLogging:

    def test_complete_pipeline_logging(
        self, stages, project_root, capsys
    ):
        result = pipeline.run(
            MagicMock(),
            project_root,
            "config/project.json",
            "dev",
            "ingest.json",
        )

        output = capsys.readouterr().err

        records = [
            json.loads(line)
            for line in output.splitlines()
        ]

        operations = {
            record.get("operation")
            for record in records
        }

        assert "pipeline.prepare" in operations
        assert "pipeline.execute" in operations
        assert "pipeline._run" in operations

        execution_id = result["metadata"]["execution_id"]

        assert all(
            record["execution_id"] == execution_id
            for record in records
        )

        assert all(
            record["duration_ms"] >= 0
            for record in records
            if "operation" in record
        )

    def test_failed_preparation_logging(
        self, stages, project_root, capsys
    ):
        with pytest.raises(ValueError):
            pipeline.run(
                MagicMock(),
                project_root,
                "config/project.json",
                "unknown",
                "ingest.json",
            )

        records = [
            json.loads(line)
            for line in capsys.readouterr().err.splitlines()
        ]

        assert any(
            record.get("operation") == "pipeline.prepare"
            and record.get("status") == "failed"
            for record in records
        )

        assert any(
            record.get("operation") == "pipeline._run"
            and record.get("status") == "failed"
            for record in records
        )

        assert stages.mock_calls == []


class TestPipelineErrorReporting:

    @pytest.fixture
    def error_directory(self, project_root):
        path = project_root / "config/environments/dev.json"

        config = json.loads(
            path.read_text(encoding="utf-8")
        )

        config["storage_root"] = str(project_root)
        config["operations"] = {
            "errors": "operations/errors",
        }

        path.write_text(
            json.dumps(config),
            encoding="utf-8",
        )

        return project_root / "operations/errors"

    def test_failed_pipeline_persists_error(
        self, stages, project_root, error_directory
    ):
        error = RuntimeError("Write failed")
        stages.write.side_effect = error

        with pytest.raises(RuntimeError) as caught:
            pipeline.run(
                MagicMock(),
                project_root,
                "config/project.json",
                "dev",
                "ingest.json",
                correlation_id="research-001",
            )

        assert caught.value is error

        files = list(error_directory.rglob("*.json"))

        assert len(files) == 1

        record = json.loads(
            files[0].read_text(encoding="utf-8")
        )

        metadata = record["execution"]

        assert record["schema_version"] == 1
        assert record["classification"] == "technical"
        assert record["exception"]["type"] == "RuntimeError"
        assert record["exception"]["stack_trace"]

        assert metadata["project"] == "pigeon_research"
        assert metadata["pipeline"] == "bronze.ingest"
        assert metadata["environment"] == "dev"
        assert metadata["status"] == "failed"
        assert metadata["end_time"] is not None
        assert metadata["correlation_id"] == "research-001"

        assert files[0].name == (
            f'{metadata["execution_id"]}_'
            f'{record["error_id"]}.json'
        )

    def test_error_persistence_failure_preserves_exception(
        self, stages, project_root, error_directory,
        monkeypatch, capsys
    ):
        error = RuntimeError("Write failed")
        stages.write.side_effect = error

        persist = MagicMock(
            side_effect=OSError("Storage unavailable")
        )

        monkeypatch.setattr(
            pipeline.error_reporting, "persist", persist
        )

        with pytest.raises(RuntimeError) as caught:
            pipeline.run(
                MagicMock(),
                project_root,
                "config/project.json",
                "dev",
                "ingest.json",
            )

        assert caught.value is error

        persist.assert_called_once()

        assert not list(error_directory.rglob("*.json"))

        assert (
            "Structured error reporting failed"
            in capsys.readouterr().err
        )

    def test_metadata_failure_preserves_exception(
        self, stages, project_root, error_directory,
        monkeypatch
    ):
        error = RuntimeError("Write failed")
        stages.write.side_effect = error

        failure = MagicMock(
            side_effect=RuntimeError(
                "Metadata update failed"
            )
        )

        monkeypatch.setattr(
            pipeline.execution, "failure", failure
        )

        with pytest.raises(RuntimeError) as caught:
            pipeline.run(
                MagicMock(),
                project_root,
                "config/project.json",
                "dev",
                "ingest.json",
            )

        assert caught.value is error

        failure.assert_called_once()

        files = list(error_directory.rglob("*.json"))

        assert len(files) == 1

        record = json.loads(
            files[0].read_text(encoding="utf-8")
        )

        assert record["execution"]["status"] == "failed"
        assert record["exception"]["type"] == "RuntimeError"

    def test_successful_pipeline_creates_no_error(
        self, stages, project_root, error_directory
    ):
        result = pipeline.run(
            MagicMock(),
            project_root,
            "config/project.json",
            "dev",
            "ingest.json",
        )

        assert result["metadata"]["status"] == "success"
        assert not list(error_directory.rglob("*.json"))


class TestPreparationFailureReporting:

    @pytest.mark.parametrize(
        "pipeline_file",
        ["missing.json", "invalid.json"],
    )
    def test_preparation_failure_persists_records(
        self, project_root, stages, capsys, pipeline_file
    ):
        environment_path = next(
            project_root.rglob("dev.json")
        )

        settings = json.loads(environment_path.read_text())
        settings["storage_root"] = str(project_root)
        settings["operations"] = {
            "executions": "operations/executions",
            "errors": "operations/errors",
        }

        environment_path.write_text(json.dumps(settings))

        if pipeline_file == "invalid.json":
            pipeline_path = next(
                project_root.rglob("ingest.json")
            )
            pipeline_path.with_name(pipeline_file).write_text("{}")

        with pytest.raises((FileNotFoundError, ValueError)):
            pipeline.run(
                MagicMock(),
                project_root,
                "config/project.json",
                "dev",
                pipeline_file,
                batch_id="batch-001",
                correlation_id="measurements-001",
            )

        executions = list(
            (project_root / "operations/executions").rglob("*.json")
        )
        errors = list(
            (project_root / "operations/errors").rglob("*.json")
        )

        assert len(executions) == 1
        assert len(errors) == 1

        execution_record = json.loads(executions[0].read_text())
        error_record = json.loads(errors[0].read_text())

        assert execution_record["status"] == "failed"
        assert execution_record["operations"] == []
        assert execution_record["operation_id"] is None
        assert execution_record["pipeline"] is None

        for name in (
            "batch_id",
            "correlation_id",
            "execution_id",
        ):
            assert error_record["execution"][name] == (
                execution_record[name]
            )

        assert execution_record["batch_id"] == "batch-001"
        assert execution_record["correlation_id"] == "measurements-001"

        assert "operations" not in error_record["execution"]

        logs = [
            json.loads(line)
            for line in capsys.readouterr().err.splitlines()
        ]

        assert logs

        assert all(
            record["execution_id"] == execution_record["execution_id"]
            for record in logs
        )

        assert stages.mock_calls == []
