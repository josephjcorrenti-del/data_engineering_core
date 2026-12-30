########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261212
# Description:         Pipeline preparation and execution coordination.
#
########################################################################

"""Prepare and execute configured data pipelines."""

from data_engineering_core.application_logging import instrument

import logging
from collections.abc import Collection
from pathlib import Path
from typing import Any

from data_engineering_core import (
    application_logging,
    configuration,
    environment,
    error_reporting,
    execution,
    location,
    manipulate,
    read,
    view,
    write,
)


def _load_project_environment(
    root: Path,
    project_config: str | Path,
    environment_name: str,
    resolved: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Load project and environment without requiring a pipeline."""
    project = configuration.load(
        location._within_directory(
            root, project_config, "Project configuration"
        )
    )
    configuration.validate_project(project)

    if resolved is not None:
        resolved["project"] = project

    directories = project["directories"]

    environment_path = environment.resolve_environment_config(
        environment_name,
        location._within_directory(
            root, directories["environments"],
            "Environment configuration directory",
        ),
    )

    environment_config = configuration.load(environment_path)

    if resolved is not None:
        configuration.validate_environment(environment_config)
        resolved["environment"] = environment_config

    return project, environment_config


@instrument(parameters=('environment_name',))
def prepare(
    project_root: str | Path,
    project_config: str | Path,
    environment_name: str,
    pipeline_config: str | Path,
    *,
    audit_override: dict[str, Any] | None = None,
    available_datasets: Collection[str] = (),
    _resolved: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Load, resolve and validate pipeline configuration."""
    root = Path(project_root)
    project, environment_config = _load_project_environment(
        root, project_config, environment_name, _resolved
    )

    directories = project["directories"]
    pipeline_directory = location._within_directory(
        root, directories["pipelines"], "Pipeline configuration directory"
    )
    processing_config = configuration.load(
        location._within_directory(
            pipeline_directory, pipeline_config, "Pipeline configuration"
        )
    )

    config = configuration.resolve_configuration(
        project,
        environment_config,
        processing_config,
        audit_override=audit_override,
        available_datasets=available_datasets,
    )

    # Reject paths escaping the project before any configured processing.
    if "sql" in directories:
        location._within_directory(
            root, directories["sql"], "SQL directory"
        )

    for step in config["pipeline"].get("manipulate", []):
        location._within_directory(root, step["sql"], "SQL file")

    return config


@instrument()
def execute(
    spark: Any,
    config: dict[str, Any],
    project_root: str | Path,
    datasets: dict[str, Any] | None = None,
    *,
    metadata: dict[str, Any] | None = None,
    audit_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Execute configured processing stages in order."""
    view.validate_session(spark)
    results = dict(datasets or {})
    processing = config["pipeline"]

    if processing.get("manipulate"):
        for name, dataframe in results.items():
            view.register(dataframe, name)

    if processing.get("in"):
        results.update(
            read.inputs(
                spark,
                config,
                metadata=metadata,
                audit_records=audit_records,
            )
        )

    if processing.get("manipulate"):
        results = manipulate.steps(
            spark,
            config,
            project_root,
            results,
            metadata=metadata,
            audit_records=audit_records,
        )

    if processing.get("out"):
        write.outputs(
            results,
            config,
            metadata=metadata,
            audit_records=audit_records,
        )

    return results


def run(
    spark: Any,
    project_root: str | Path,
    project_config: str | Path,
    environment_name: str,
    pipeline_config: str | Path,
    *,
    datasets: dict[str, Any] | None = None,
    audit_override: dict[str, Any] | None = None,
    batch_id: str | None = None,
    correlation_id: str | None = None,
    project_git_commit: str | None = None,
    core_git_commit: str | None = None,
) -> dict[str, Any]:
    """Prepare and execute a complete pipeline."""
    with application_logging.session():
        return _run(
            spark,
            project_root,
            project_config,
            environment_name,
            pipeline_config,
            datasets=datasets,
            audit_override=audit_override,
            batch_id=batch_id,
            correlation_id=correlation_id,
            project_git_commit=project_git_commit,
            core_git_commit=core_git_commit,
        )


@instrument()
def _report_initialization_failure(
    project_root: str | Path,
    project_config: str | Path,
    environment_name: str,
    error: BaseException,
    *,
    batch_id: str | None,
    correlation_id: str | None,
    project_git_commit: str | None,
    core_git_commit: str | None,
) -> None:
    """Report a failure when execution.start has not returned metadata."""
    resolved = {}

    try:
        _load_project_environment(
            Path(project_root), project_config, environment_name, resolved
        )
    except Exception:
        # Only validated configuration may be used for persistence.
        # Configuration functions report their own failures through logging.
        pass

    metadata = {
        "project": resolved.get("project", {}).get("name"),
        "pipeline": None,
        "environment": environment_name,
        "execution_id": None,
        "batch_id": batch_id,
        "correlation_id": correlation_id,
        "operation_id": None,
        "start_time": None,
        "end_time": None,
        "status": "failed",
        "core_version": None,
        "project_git_commit": project_git_commit,
        "core_git_commit": core_git_commit,
    }

    # Replay buffered logs with known identifiers, without attempting
    # execution-specific log storage for an execution without an ID.
    try:
        application_logging.configure({}, metadata)
    except Exception:
        pass

    operations = resolved.get("environment", {}).get("operations", {})
    if operations.get("errors"):
        error_reporting.report_failure(resolved, metadata, error)


@instrument()
def _run(
    spark: Any,
    project_root: str | Path,
    project_config: str | Path,
    environment_name: str,
    pipeline_config: str | Path,
    *,
    datasets: dict[str, Any] | None = None,
    audit_override: dict[str, Any] | None = None,
    batch_id: str | None = None,
    correlation_id: str | None = None,
    project_git_commit: str | None = None,
    core_git_commit: str | None = None,
) -> dict[str, Any]:
    """Execute the complete pipeline within its logging session."""
    resolved = {}

    try:
        metadata = execution.start(
            resolved,
            environment_name,
            batch_id=batch_id,
            correlation_id=correlation_id,
            project_git_commit=project_git_commit,
            core_git_commit=core_git_commit,
        )
    except Exception as error:
        try:
            _report_initialization_failure(
                project_root,
                project_config,
                environment_name,
                error,
                batch_id=batch_id,
                correlation_id=correlation_id,
                project_git_commit=project_git_commit,
                core_git_commit=core_git_commit,
            )
        except Exception:
            # The original initialization exception remains authoritative.
            pass
        raise

    config = resolved
    audit_records = []
    persistence_attempted = False

    try:
        config = prepare(
            project_root,
            project_config,
            environment_name,
            pipeline_config,
            audit_override=audit_override,
            available_datasets=(datasets or {}).keys(),
            _resolved=resolved,
        )

        metadata["project"] = config["project"]["name"]
        metadata["pipeline"] = config["pipeline"]["name"]
        metadata["operations"] = execution.operation_manifest(config)

        application_logging.configure(config, metadata)

        results = execute(
            spark,
            config,
            project_root,
            datasets,
            metadata=metadata,
            audit_records=audit_records,
        )

        execution.success(metadata)

        if config["environment"].get("operations", {}).get("executions"):
            persistence_attempted = True
            execution.persist(config, metadata)

    except Exception as error:
        try:
            execution.failure(metadata)
        except Exception:
            metadata["status"] = "failed"

        if metadata["project"] is None:
            metadata["project"] = resolved.get("project", {}).get("name")

        if config is resolved:
            try:
                application_logging.configure({}, metadata)
            except Exception:
                pass

        operations = config.get("environment", {}).get("operations", {})

        if operations.get("executions") and not persistence_attempted:
            try:
                execution.persist(config, metadata)
            except Exception:
                logging.getLogger(__name__).error(
                    "Execution metadata persistence failed",
                    exc_info=True,
                )

        if operations.get("errors"):
            error_reporting.report_failure(
                config,
                metadata,
                error,
            )

        raise

    return {
        "metadata": metadata,
        "datasets": results,
        "audits": audit_records,
    }
