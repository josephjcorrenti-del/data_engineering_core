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

        assert metadata["correlation_id"] == metadata["execution_id"]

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
        first = execution.start(configuration, "dev")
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
