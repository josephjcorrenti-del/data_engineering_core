########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261212
# Description:         Pipeline preparation and execution coordination.
#
########################################################################

"""Prepare and execute configured data pipelines."""

from collections.abc import Collection
from pathlib import Path
from typing import Any

from data_engineering_core import (
    configuration,
    environment,
    execution,
    manipulate,
    read,
    view,
    write,
)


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


def execute(
    spark: Any,
    config: dict[str, Any],
    project_root: str | Path,
    datasets: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute configured processing stages in order."""
    results = dict(datasets or {})
    processing = config["pipeline"]

    if processing.get("manipulate"):
        for name, dataframe in results.items():
            view.register(dataframe, name)

    if processing.get("in"):
        results.update(read.inputs(spark, config))

    if processing.get("manipulate"):
        results = manipulate.steps(
            spark,
            config,
            project_root,
            results,
        )

    if processing.get("out"):
        write.outputs(results, config)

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

    try:
        results = execute(
            spark,
            config,
            project_root,
            datasets,
        )
    except Exception:
        execution.failure(metadata)
        raise

    execution.success(metadata)

    return {
        "metadata": metadata,
        "datasets": results,
    }
