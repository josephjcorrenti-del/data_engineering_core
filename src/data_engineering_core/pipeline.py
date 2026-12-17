########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261212
# Description:         Pipeline preparation and execution coordination.
#
########################################################################

"""Prepare and execute configured data pipelines."""

from data_engineering_core.application_logging import instrument

from collections.abc import Collection
from pathlib import Path
from typing import Any

from data_engineering_core import (
    application_logging,
    configuration,
    environment,
    error_reporting,
    execution,
    manipulate,
    read,
    view,
    write,
)


@instrument(parameters=('environment_name',))
def prepare(
    project_root: str | Path,
    project_config: str | Path,
    environment_name: str,
    pipeline_config: str | Path,
    *,
    audit_override: dict[str, Any] | None = None,
    available_datasets: Collection[str] = (),
) -> dict[str, Any]:
    """Load, resolve and validate pipeline configuration."""
    root = Path(project_root)

    project = configuration.load(root / project_config)

    configuration.validate_project(project)

    directories = project["directories"]

    environment_path = environment.resolve_environment_config(
        environment_name,
        root / directories["environments"],
    )

    environment_config = configuration.load(environment_path)

    processing_config = configuration.load(
        root / directories["pipelines"] / pipeline_config
    )

    return configuration.resolve_configuration(
        project,
        environment_config,
        processing_config,
        audit_override=audit_override,
        available_datasets=available_datasets,
    )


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
            correlation_id=correlation_id,
            project_git_commit=project_git_commit,
            core_git_commit=core_git_commit,
        )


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
    correlation_id: str | None = None,
    project_git_commit: str | None = None,
    core_git_commit: str | None = None,
) -> dict[str, Any]:
    """Execute the complete pipeline within its logging session."""
    config = prepare(
        project_root,
        project_config,
        environment_name,
        pipeline_config,
        audit_override=audit_override,
        available_datasets=(datasets or {}).keys(),
    )

    metadata = execution.start(
        config,
        environment_name,
        correlation_id=correlation_id,
        project_git_commit=project_git_commit,
        core_git_commit=core_git_commit,
    )

    audit_records = []

    try:
        application_logging.configure(config, metadata)

        results = execute(
            spark,
            config,
            project_root,
            datasets,
            metadata=metadata,
            audit_records=audit_records,
        )
    except Exception as error:
        try:
            execution.failure(metadata)
        except Exception:
            metadata["status"] = "failed"

        error_reporting.report_failure(
            config,
            metadata,
            error,
        )
        raise

    execution.success(metadata)

    return {
        "metadata": metadata,
        "datasets": results,
        "audits": audit_records,
    }
