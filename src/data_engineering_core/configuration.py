########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261208
# Description:         Reusable configuration functionality.
#
########################################################################

"""Configuration loading and validation functionality."""

from data_engineering_core.application_logging import (
    instrument,
    validate_level,
)


from collections.abc import Collection
from copy import deepcopy
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any
import re

from data_engineering_core import audit, read


_CORE_DEFAULTS: dict[str, Any] = {
    "defaults": {
        "write": {
            "mode": "overwrite",
        },
    },
    "logging": {
        "level": "INFO",
        "console": True,
        "persistent": False,
    },
    "audit": {
        "enabled": True,
        "persistent": False,
        "verify_destination": False,
    },
}


@instrument(parameters=('path',))
def load(path: str | Path) -> dict[str, Any]:
    """Load a JSON configuration file."""

    return read.json_as_dict(path)


def _validate_properties(
    config: dict[str, Any],
    required: dict[str, type],
    optional: dict[str, type],
) -> None:
    """Validate required, optional and unknown properties."""

    if not isinstance(config, dict):
        raise ValueError("Configuration must be a dictionary.")

    for name in required:
        if name not in config:
            raise ValueError(f"Missing required property: {name}")

    allowed = {**required, **optional}

    for name, value in config.items():
        if name not in allowed:
            raise ValueError(f"Unknown property: {name}")

        expected_type = allowed[name]

        if not isinstance(value, expected_type):
            raise ValueError(
                f"Property {name} must be "
                f"{expected_type.__name__}."
            )


def _validate_nonempty_string(value: str, name: str) -> None:
    """Reject empty or whitespace-only strings."""

    if not value.strip():
        raise ValueError(f"Property {name} must not be empty.")


def _validate_relative_path(value: str, name: str) -> None:
    """Validate a project-relative path across platforms."""

    _validate_nonempty_string(value, name)

    posix_path = PurePosixPath(value)
    windows_path = PureWindowsPath(value)

    if (
        re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", value)
        or posix_path.is_absolute()
        or windows_path.drive
        or windows_path.root
        or ".." in posix_path.parts
        or ".." in windows_path.parts
    ):
        raise ValueError(
            f"Property {name} must be a relative path."
        )


def _validate_logging(config: dict[str, Any]) -> None:
    """Validate logging configuration."""

    _validate_properties(
        config,
        required={},
        optional={
            "level": str,
            "console": bool,
            "persistent": bool,
            "levels": dict,
            "capture_parameters": bool,
        },
    )

    if "level" in config:
        _validate_nonempty_string(config["level"], "logging.level")
        validate_level(config["level"])

    for namespace, level in config.get("levels", {}).items():
        _validate_nonempty_string(namespace, "logging namespace")

        if not isinstance(level, str):
            raise ValueError(
                f"Logging level for {namespace} must be str."
            )

        _validate_nonempty_string(level, f"logging.levels.{namespace}")
        validate_level(level)


def _validate_audit(config: dict[str, Any]) -> None:
    """Validate audit configuration."""

    _validate_properties(
        config,
        required={},
        optional={
            "enabled": bool,
            "persistent": bool,
            "verify_destination": bool,
            "metrics": dict,
        },
    )

    for name, expression in config.get("metrics", {}).items():
        _validate_nonempty_string(name, "audit metric name")

        if not isinstance(expression, str):
            raise ValueError(
                f"Audit metric {name} must be str."
            )

        _validate_nonempty_string(expression, f"audit.metrics.{name}")

    audit.expressions(config)


def _validate_no_null(value: Any, name: str) -> None:
    """Reject explicit null values within configuration settings."""

    if value is None:
        raise ValueError(f"Property {name} must not be null.")

    if isinstance(value, dict):
        for key, item in value.items():
            _validate_no_null(item, f"{name}.{key}")

    elif isinstance(value, list):
        for index, item in enumerate(value):
            _validate_no_null(item, f"{name}[{index}]")


def _validate_operation_defaults(
    config: dict[str, Any],
    name: str,
) -> None:
    """Validate framework-controlled operation defaults."""

    if not isinstance(config, dict):
        raise ValueError(f"Property {name} must be dict.")

    if "options" in config:
        if not isinstance(config["options"], dict):
            raise ValueError(f"Property {name}.options must be dict.")

    _validate_no_null(config, name)


def _validate_defaults(config: dict[str, Any]) -> None:
    """Validate general and format-specific processing defaults."""

    _validate_properties(
        config,
        required={},
        optional={
            "read": dict,
            "write": dict,
        },
    )

    for operation, settings in config.items():
        name = f"defaults.{operation}"

        _validate_operation_defaults(settings, name)

        if "formats" not in settings:
            continue

        formats = settings["formats"]

        if not isinstance(formats, dict):
            raise ValueError(f"Property {name}.formats must be dict.")

        for data_format, format_settings in formats.items():
            _validate_nonempty_string(data_format, "format name")

            if isinstance(format_settings, dict) and "formats" in format_settings:
                raise ValueError(
                    f"Nested formats are not supported: "
                    f"{name}.formats.{data_format}"
                )

            _validate_operation_defaults(
                format_settings,
                f"{name}.formats.{data_format}",
            )


@instrument()
def validate_project(config: dict[str, Any]) -> None:
    """Validate the project configuration structure."""

    _validate_properties(
        config,
        required={
            "name": str,
            "directories": dict,
        },
        optional={
            "description": str,
            "defaults": dict,
            "logging": dict,
            "audit": dict,
        },
    )

    _validate_properties(
        config["directories"],
        required={
            "environments": str,
            "pipelines": str,
        },
        optional={
            "sql": str,
        },
    )

    _validate_nonempty_string(config["name"], "name")

    for name, value in config["directories"].items():
        _validate_relative_path(value, f"directories.{name}")

    if "logging" in config:
        _validate_logging(config["logging"])

    if "audit" in config:
        _validate_audit(config["audit"])

    if "defaults" in config:
        _validate_defaults(config["defaults"])


@instrument()
def validate_environment(config: dict[str, Any]) -> None:
    """Validate the environment configuration structure."""

    _validate_properties(
        config,
        required={
            "catalog": str,
            "storage_root": str,
        },
        optional={
            "operations": dict,
            "defaults": dict,
            "logging": dict,
            "audit": dict,
        },
    )

    _validate_nonempty_string(config["catalog"], "catalog")
    _validate_nonempty_string(config["storage_root"], "storage_root")

    if "operations" in config:
        _validate_properties(
            config["operations"],
            required={},
            optional={
                "logs": str,
                "audits": str,
                "errors": str,
                "executions": str,
                "provenance": str,
                "quality": str,
            },
        )

        for name, value in config["operations"].items():
            _validate_relative_path(value, f"operations.{name}")

    if "defaults" in config:
        _validate_defaults(config["defaults"])

    if "logging" in config:
        _validate_logging(config["logging"])

    if "audit" in config:
        _validate_audit(config["audit"])


@instrument()
def validate_pipeline(config: dict[str, Any]) -> None:
    """Validate the pipeline configuration structure."""

    _validate_properties(
        config,
        required={
            "name": str,
        },
        optional={
            "description": str,
            "in": dict,
            "manipulate": list,
            "out": dict,
            "defaults": dict,
            "logging": dict,
            "audit": dict,
        },
    )

    _validate_nonempty_string(config["name"], "name")

    if not any(
        config.get(section)
        for section in ("in", "manipulate", "out")
    ):
        raise ValueError(
            "Pipeline must contain at least one processing operation."
        )

    if "defaults" in config:
        _validate_defaults(config["defaults"])

    if "logging" in config:
        _validate_logging(config["logging"])

    if "audit" in config:
        _validate_audit(config["audit"])

    for name, definition in config.get("in", {}).items():
        _validate_nonempty_string(name, "input dataset name")
        _validate_input(definition)

    for definition in config.get("manipulate", []):
        _validate_manipulation(definition)

    for name, definition in config.get("out", {}).items():
        _validate_nonempty_string(name, "output operation name")
        _validate_output(definition)

    _validate_dataset_names(config)


def _validate_input(config: dict[str, Any]) -> None:
    """Validate an individual input definition."""

    _validate_operation_defaults(config, "input")

    for name in ("type", "location", "format"):
        if name in config:
            if not isinstance(config[name], str):
                raise ValueError(f"Property {name} must be str.")

            _validate_nonempty_string(config[name], name)

    if "type" in config:
        if config["type"] not in ("file", "table"):
            raise ValueError("Input type must be file or table.")

    if "audit" in config:
        _validate_audit(config["audit"])


def _validate_manipulation(config: dict[str, Any]) -> None:
    """Validate an individual manipulation definition."""

    _validate_properties(
        config,
        required={
            "sql": str,
        },
        optional={
            "result": str,
            "audit": dict,
        },
    )

    _validate_relative_path(config["sql"], "sql")

    if "result" in config:
        _validate_nonempty_string(config["result"], "result")

    if "audit" in config:
        _validate_audit(config["audit"])


def _validate_output(config: dict[str, Any]) -> None:
    """Validate an individual output definition."""

    _validate_operation_defaults(config, "output")

    for name in ("source", "type", "location", "format", "mode"):
        if name in config:
            if not isinstance(config[name], str):
                raise ValueError(f"Property {name} must be str.")

            _validate_nonempty_string(config[name], name)

    if "type" in config:
        if config["type"] not in ("file", "table"):
            raise ValueError("Output type must be file or table.")

    if "partitionBy" in config:
        columns = config["partitionBy"]

        if isinstance(columns, str):
            _validate_nonempty_string(columns, "partitionBy")
        elif isinstance(columns, list):
            for column in columns:
                if not isinstance(column, str):
                    raise ValueError("Partition columns must be str.")

                _validate_nonempty_string(column, "partitionBy")
        else:
            raise ValueError("partitionBy must be str or list.")

    if "audit" in config:
        _validate_audit(config["audit"])


def _validate_dataset_names(config: dict[str, Any]) -> None:
    """Reject duplicate logical dataset definitions."""

    names: set[str] = set()

    def register(name: str) -> None:
        normalized = name.casefold()

        if normalized in names:
            raise ValueError(
                f"Duplicate logical dataset name: {name}"
            )

        names.add(normalized)

    for name in config.get("in", {}):
        register(name)

    for definition in config.get("manipulate", []):
        if "result" in definition:
            register(definition["result"])

def validate_configuration(
    project: dict[str, Any],
    environment: dict[str, Any],
    pipeline: dict[str, Any],
) -> None:
    """Validate configuration documents and their relationships."""

    validate_project(project)
    validate_environment(environment)
    validate_pipeline(pipeline)

    if pipeline.get("manipulate") and "sql" not in project["directories"]:
        raise ValueError(
            "Project SQL directory is required for manipulation."
        )


def _merge(
    base: dict[str, Any],
    override: dict[str, Any],
) -> dict[str, Any]:
    """Merge eligible configuration settings by precedence."""

    _validate_no_null(base, "base")
    _validate_no_null(override, "override")

    result = deepcopy(base)

    for name, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(name), dict):
            result[name] = _merge(result[name], value)
        else:
            result[name] = deepcopy(value)

    return result


def _resolve_format_defaults(
    defaults: dict[str, Any],
    data_format: str | None,
) -> dict[str, Any]:
    """Resolve general and format-specific operation defaults."""

    general = {
        name: value
        for name, value in defaults.items()
        if name != "formats"
    }

    specific = defaults.get("formats", {}).get(data_format, {})

    return _merge(general, specific)


def _resolve_format(
    *settings: dict[str, Any],
) -> str | None:
    """Determine the effective format from ordered settings."""

    for config in reversed(settings):
        if "format" in config:
            data_format = config["format"]

            if not isinstance(data_format, str):
                raise ValueError("Property format must be str.")

            _validate_nonempty_string(data_format, "format")

            return data_format

    return None


def _resolve_operation_defaults(
    operation: str,
    data_format: str | None,
    *configs: dict[str, Any],
) -> dict[str, Any]:
    """Resolve operation defaults across configuration levels."""

    result: dict[str, Any] = {}

    for config in configs:
        defaults = config.get("defaults", {}).get(operation, {})
        resolved = _resolve_format_defaults(defaults, data_format)
        result = _merge(result, resolved)

    return result


def _resolve_operation(
    operation: str,
    definition: dict[str, Any],
    *configs: dict[str, Any],
) -> dict[str, Any]:
    """Resolve defaults and explicit operation settings."""

    defaults = [
        config.get("defaults", {}).get(operation, {})
        for config in configs
    ]

    data_format = _resolve_format(*defaults, definition)

    resolved = _resolve_operation_defaults(
        operation, data_format, *configs
    )

    resolved = _merge(resolved, definition)

    if (
        operation == "write"
        and resolved.get("type") == "table"
        and data_format is None
    ):
        data_format = "delta"

        resolved = _resolve_operation_defaults(
            operation, data_format, *configs
        )

        resolved = _merge(resolved, definition)
        resolved.setdefault("format", data_format)

        if resolved.get("type") != "table":
            raise ValueError(
                "Format-specific defaults conflict with "
                "managed table format selection."
            )

    if resolved.get("format") != data_format:
        raise ValueError(
            "Conflicting operation format configuration."
        )

    return resolved


def _resolve_settings(
    name: str,
    *configs: dict[str, Any],
) -> dict[str, Any]:
    """Resolve a named configuration settings section."""

    result: dict[str, Any] = {}

    for config in configs:
        result = _merge(result, config.get(name, {}))

    return result


def _resolve_logging(
    *configs: dict[str, Any],
) -> dict[str, Any]:
    """Resolve effective application logging settings."""

    return _resolve_settings("logging", *configs)


def _resolve_audit(
    *configs: dict[str, Any],
    execution_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Resolve effective operational auditing settings."""

    result = _resolve_settings("audit", *configs)

    if execution_override is not None:
        _validate_audit(execution_override)
        result = _merge(result, execution_override)

    return result


@instrument()
def resolve_configuration(
    project: dict[str, Any],
    environment: dict[str, Any],
    pipeline: dict[str, Any],
    *,
    audit_override: dict[str, Any] | None = None,
    available_datasets: Collection[str] = (),
) -> dict[str, Any]:
    """Resolve project, environment and pipeline configuration."""

    validate_configuration(project, environment, pipeline)

    configs = (
        _CORE_DEFAULTS,
        project,
        environment,
        pipeline,
    )

    resolved_pipeline = {
        name: deepcopy(value)
        for name, value in pipeline.items()
        if name not in ("defaults", "logging", "audit")
    }

    for name, definition in pipeline.get("in", {}).items():
        resolved = _resolve_operation(
            "read", definition, *configs
        )

        resolved["audit"] = _resolve_operation_audit(
            "read",
            definition,
            resolved.get("format"),
            *configs,
            execution_override=audit_override,
        )

        resolved_pipeline["in"][name] = resolved

    for index, definition in enumerate(
        pipeline.get("manipulate", [])
    ):
        resolved = deepcopy(definition)

        resolved["audit"] = _resolve_audit(
            *configs,
            definition,
            execution_override=audit_override,
        )

        resolved_pipeline["manipulate"][index] = resolved

    for name, definition in pipeline.get("out", {}).items():
        resolved = _resolve_operation(
            "write", definition, *configs
        )

        resolved["audit"] = _resolve_operation_audit(
            "write",
            definition,
            resolved.get("format"),
            *configs,
            execution_override=audit_override,
        )

        resolved_pipeline["out"][name] = resolved

    result = {
        "project": {
            name: deepcopy(value)
            for name, value in project.items()
            if name not in ("defaults", "logging", "audit")
        },
        "environment": {
            name: deepcopy(value)
            for name, value in environment.items()
            if name not in ("defaults", "logging", "audit")
        },
        "pipeline": resolved_pipeline,
        "logging": _resolve_logging(*configs),
        "audit": _resolve_audit(
            *configs,
            execution_override=audit_override,
        ),
    }

    validate_effective_configuration(
        result,
        available_datasets=available_datasets,
    )

    return result


def _require_attributes(
    config: dict[str, Any],
    attributes: Collection[str],
    name: str,
) -> None:
    """Require effective operation attributes."""

    for attribute in attributes:
        if attribute not in config:
            raise ValueError(
                f"Missing required property: {name}.{attribute}"
            )


def _validate_table_location(location: str) -> None:
    """Require a catalog-relative table location."""

    parts = location.split(".")

    if (
        len(parts) != 2
        or any(not part.strip() for part in parts)
        or any(
            character in location
            for character in ("/", "\\", ":", "`")
        )
    ):
        raise ValueError(
            "Table location must use schema.table notation."
        )


def _validate_effective_location(
    config: dict[str, Any],
) -> None:
    """Validate logical locations against environment boundaries."""

    if config["type"] == "file":
        _validate_relative_path(
            config["location"], "location"
        )
    else:
        _validate_table_location(config["location"])


def _validate_effective_input(
    config: dict[str, Any],
) -> None:
    """Validate an effective read operation."""

    _validate_input(config)

    _require_attributes(
        config, ("type", "location"), "input"
    )

    if config["type"] == "file":
        _require_attributes(
            config, ("format",), "input"
        )

    _validate_effective_location(config)


def _validate_effective_output(
    config: dict[str, Any],
) -> None:
    """Validate an effective write operation."""

    _validate_output(config)

    _require_attributes(
        config,
        ("source", "type", "location", "format", "mode"),
        "output",
    )

    _validate_effective_location(config)

    if (
        config["type"] == "table"
        and config["format"].casefold() != "delta"
    ):
        raise ValueError(
            "Managed table output format must be delta."
        )


def _validate_dataset_references(
    pipeline: dict[str, Any],
    available_datasets: Collection[str],
) -> None:
    """Validate logical output dataset references."""

    names: set[str] = set()

    def register(name: str) -> None:
        if not isinstance(name, str):
            raise ValueError("Dataset name must be str.")

        _validate_nonempty_string(name, "dataset name")

        normalized = name.casefold()

        if normalized in names:
            raise ValueError(
                f"Duplicate logical dataset name: {name}"
            )

        names.add(normalized)

    for name in available_datasets:
        register(name)

    for name in pipeline.get("in", {}):
        register(name)

    for definition in pipeline.get("manipulate", []):
        if "result" in definition:
            register(definition["result"])

    for definition in pipeline.get("out", {}).values():
        source = definition["source"]

        if source.casefold() not in names:
            raise ValueError(
                f"Unknown output source dataset: {source}"
            )


def _validate_operational_storage(
    config: dict[str, Any],
) -> None:
    """Validate storage required by effective operational settings."""

    operations = config["environment"].get("operations", {})
    pipeline = config["pipeline"]

    if config["logging"].get("persistent", False):
        if "logs" not in operations:
            raise ValueError(
                "Persistent logging requires operations.logs."
            )

    audit_settings = []

    for definition in pipeline.get("in", {}).values():
        audit_settings.append(definition["audit"])

    for definition in pipeline.get("manipulate", []):
        audit_settings.append(definition["audit"])

    for definition in pipeline.get("out", {}).values():
        audit_settings.append(definition["audit"])

    if not audit_settings:
        audit_settings.append(config["audit"])

    requires_storage = any(
        settings.get("enabled", True)
        and settings.get("persistent", False)
        for settings in audit_settings
    )

    if requires_storage and "audits" not in operations:
        raise ValueError(
            "Persistent auditing requires operations.audits."
        )


@instrument()
def validate_effective_configuration(
    config: dict[str, Any],
    *,
    available_datasets: Collection[str] = (),
) -> None:
    """Validate resolved configuration before processing."""

    _validate_properties(
        config,
        required={
            "project": dict,
            "environment": dict,
            "pipeline": dict,
            "logging": dict,
            "audit": dict,
        },
        optional={},
    )

    project = config["project"]
    environment = config["environment"]
    pipeline = config["pipeline"]

    validate_configuration(
        project, environment, pipeline
    )

    _validate_logging(config["logging"])
    _validate_audit(config["audit"])

    for definition in pipeline.get("in", {}).values():
        _validate_effective_input(definition)
        _require_attributes(definition, ("audit",), "input")

    for definition in pipeline.get("manipulate", []):
        _require_attributes(
            definition, ("audit",), "manipulation"
        )

    for definition in pipeline.get("out", {}).values():
        _validate_effective_output(definition)
        _require_attributes(definition, ("audit",), "output")

    _validate_dataset_references(
        pipeline, available_datasets
    )

    _validate_operational_storage(config)


def _resolve_operation_audit(
    operation: str,
    definition: dict[str, Any],
    data_format: str | None,
    *configs: dict[str, Any],
    execution_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Resolve audit settings while preserving scope precedence."""

    result: dict[str, Any] = {}

    for config in configs:
        result = _merge(result, config.get("audit", {}))

        defaults = config.get("defaults", {}).get(operation, {})

        resolved = _resolve_format_defaults(
            defaults, data_format
        )

        operation_audit = resolved.get("audit", {})
        _validate_audit(operation_audit)

        result = _merge(result, operation_audit)

    result = _merge(result, definition.get("audit", {}))

    if execution_override is not None:
        _validate_audit(execution_override)
        result = _merge(result, execution_override)

    return result