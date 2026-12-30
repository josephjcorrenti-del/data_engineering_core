########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Tests for pipeline execution metadata.
#
########################################################################

import json
from copy import deepcopy
from datetime import UTC, datetime
from importlib.metadata import version
from uuid import UUID

import pytest

from data_engineering_core import execution


@pytest.fixture
def configuration():
    return {
        "project": {"name": "pigeon_research"},
        "environment": {
            "catalog": "sandbox",
            "storage_root": "/Volumes/sandbox",
        },
        "pipeline": {"name": "bronze.ingest_measurements"},
        "logging": {},
        "audit": {},
    }


class TestExecutionStart:

    def test_execution_metadata_schema(self, configuration):
        metadata = execution.start(configuration, "dev")

        assert set(metadata) == {
            "project",
            "pipeline",
            "environment",
            "execution_id",
            "correlation_id",
            "batch_id",
            "operation_id",
            "operations",
            "start_time",
            "end_time",
            "status",
            "core_version",
            "project_git_commit",
            "core_git_commit",
        }

    def test_project_identification(self, configuration):
        metadata = execution.start(configuration, "dev")

        assert metadata["project"] == "pigeon_research"

    def test_pipeline_identification(self, configuration):
        metadata = execution.start(configuration, "dev")

        assert metadata["pipeline"] == "bronze.ingest_measurements"

    def test_environment_identification(self, configuration):
        metadata = execution.start(configuration, "dev")

        assert metadata["environment"] == "dev"

    def test_execution_identifier_is_uuid4(self, configuration):
        metadata = execution.start(configuration, "dev")

        assert UUID(metadata["execution_id"]).version == 4

    def test_execution_identifiers_are_unique(self, configuration):
        first = execution.start(configuration, "dev")
        second = execution.start(configuration, "dev")

        assert first["execution_id"] != second["execution_id"]

    def test_default_correlation_identifier(self, configuration):
        metadata = execution.start(configuration, "dev")

        assert metadata["correlation_id"] is None

    def test_caller_supplied_correlation_identifier(self, configuration):
        metadata = execution.start(
            configuration,
            "dev",
            correlation_id="research-batch-001",
        )

        assert metadata["correlation_id"] == "research-batch-001"

    def test_related_executions_share_correlation_identifier(
        self, configuration
    ):
        first = execution.start(
            configuration, "dev", correlation_id="research-001"
        )
        second = execution.start(
            configuration,
            "dev",
            correlation_id=first["correlation_id"],
        )

        assert first["execution_id"] != second["execution_id"]
        assert first["correlation_id"] == second["correlation_id"]

    def test_start_timestamp_is_utc(self, configuration):
        before = datetime.now(UTC)
        metadata = execution.start(configuration, "dev")
        after = datetime.now(UTC)

        timestamp = datetime.fromisoformat(metadata["start_time"])

        assert timestamp.utcoffset() == UTC.utcoffset(None)
        assert before <= timestamp <= after

    def test_initial_execution_status(self, configuration):
        metadata = execution.start(configuration, "dev")

        assert metadata["status"] == "running"
        assert metadata["end_time"] is None

    def test_installed_core_version(self, configuration):
        metadata = execution.start(configuration, "dev")

        assert metadata["core_version"] == version(
            "data-engineering-core"
        )

    def test_git_identifiers_are_optional(self, configuration):
        metadata = execution.start(configuration, "dev")

        assert metadata["project_git_commit"] is None
        assert metadata["core_git_commit"] is None

    def test_caller_supplied_git_identifiers(self, configuration):
        metadata = execution.start(
            configuration,
            "dev",
            project_git_commit="abc123",
            core_git_commit="def456",
        )

        assert metadata["project_git_commit"] == "abc123"
        assert metadata["core_git_commit"] == "def456"

    def test_configuration_is_not_modified(self, configuration):
        original = deepcopy(configuration)

        execution.start(configuration, "dev")

        assert configuration == original

    def test_metadata_is_json_serializable(self, configuration):
        metadata = execution.start(configuration, "dev")

        assert json.loads(json.dumps(metadata)) == metadata


class TestExecutionCompletion:

    @pytest.mark.parametrize(
        ("complete", "expected_status"),
        [
            (execution.success, "success"),
            (execution.failure, "failed"),
        ],
    )
    def test_completion_status(
        self, configuration, complete, expected_status
    ):
        metadata = execution.start(configuration, "dev")

        complete(metadata)

        assert metadata["status"] == expected_status

    @pytest.mark.parametrize(
        "complete",
        [execution.success, execution.failure],
    )
    def test_completion_timestamp(self, configuration, complete):
        metadata = execution.start(configuration, "dev")
        before = datetime.now(UTC)

        complete(metadata)

        after = datetime.now(UTC)
        start_time = datetime.fromisoformat(metadata["start_time"])
        end_time = datetime.fromisoformat(metadata["end_time"])

        assert end_time.utcoffset() == UTC.utcoffset(None)
        assert before <= end_time <= after
        assert end_time >= start_time

    @pytest.mark.parametrize(
        "complete",
        [execution.success, execution.failure],
    )
    def test_completion_preserves_execution_identity(
        self, configuration, complete
    ):
        metadata = execution.start(configuration, "dev")
        original = metadata.copy()

        complete(metadata)

        for name, value in original.items():
            if name not in ("status", "end_time"):
                assert metadata[name] == value

    @pytest.mark.parametrize(
        "complete",
        [execution.success, execution.failure],
    )
    def test_completed_metadata_is_json_serializable(
        self, configuration, complete
    ):
        metadata = execution.start(configuration, "dev")

        complete(metadata)

        assert json.loads(json.dumps(metadata)) == metadata


class TestOperationalIdentifiers:

    def test_generated_batch_identifier(self, configuration):
        first = execution.start(configuration, "dev")
        second = execution.start(configuration, "dev")

        assert UUID(first["batch_id"]).version == 4
        assert first["batch_id"] != second["batch_id"]

    def test_shared_batch_identifier(self, configuration):
        first = execution.start(configuration, "dev")
        second = execution.start(
            configuration,
            "dev",
            batch_id=first["batch_id"],
        )

        assert first["batch_id"] == second["batch_id"]
        assert first["execution_id"] != second["execution_id"]
        assert second["correlation_id"] is None

    def test_operation_manifest(self, configuration):
        configuration["pipeline"].update({
            "in": {
                "measurements": {},
                "breeds": {},
            },
            "manipulate": [
                {"sql": "standardize.sql", "result": "standardized"},
                {"sql": "validate.sql"},
            ],
            "out": {
                "measurements": {},
            },
        })

        metadata = execution.start(configuration, "dev")
        operations = metadata["operations"]

        assert [item["sequence"] for item in operations] == [
            1, 2, 3, 4, 5
        ]

        assert [item["operation"] for item in operations] == [
            "read", "read", "manipulate", "manipulate", "write"
        ]

        assert [item["name"] for item in operations] == [
            "measurements",
            "breeds",
            "standardized",
            "validate.sql",
            "measurements",
        ]

        assert all(
            item["status"] == "unexecuted"
            for item in operations
        )

        identifiers = {
            item["operation_id"] for item in operations
        }

        assert len(identifiers) == 5
        assert all(UUID(value).version == 4 for value in identifiers)

    def test_operation_status_and_context(self, configuration):
        configuration["pipeline"]["in"] = {
            "first": {},
            "second": {},
            "third": {},
        }

        metadata = execution.start(configuration, "dev")
        operations = metadata["operations"]

        with execution.operation(metadata, "read", 0):
            assert metadata["operation_id"] == (
                operations[0]["operation_id"]
            )

        assert metadata["operation_id"] is None

        error = RuntimeError("Processing failed")

        with pytest.raises(RuntimeError) as caught:
            with execution.operation(metadata, "read", 1):
                raise error

        assert caught.value is error
        assert metadata["operation_id"] is None

        assert [item["status"] for item in operations] == [
            "success",
            "failed",
            "unexecuted",
        ]


class TestExecutionPersistence:

    def test_persist_completed_execution(self, configuration, tmp_path):
        import json

        configuration["environment"]["storage_root"] = str(tmp_path)
        configuration["environment"]["operations"] = {
            "executions": "operations/executions"
        }

        metadata = execution.start(configuration, "dev")
        execution.success(metadata)

        path = execution.persist(configuration, metadata)

        day = metadata["start_time"][:10].replace("-", "")

        assert path == (
            tmp_path
            / "operations"
            / "executions"
            / day
            / f'{metadata["execution_id"]}.json'
        )

        assert json.loads(path.read_text()) == {
            "schema_version": 1,
            **metadata,
        }

        with pytest.raises(FileExistsError):
            execution.persist(configuration, metadata)

    def test_reject_running_execution(self, configuration, tmp_path):
        configuration["environment"]["storage_root"] = str(tmp_path)
        configuration["environment"]["operations"] = {
            "executions": "operations/executions"
        }

        metadata = execution.start(configuration, "dev")

        with pytest.raises(ValueError):
            execution.persist(configuration, metadata)

        assert not (tmp_path / "operations").exists()
