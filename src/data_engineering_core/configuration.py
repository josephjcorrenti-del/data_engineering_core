########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261208
# Description:         Reusable configuration functionality.
#
########################################################################

"""Configuration loading and validation functionality."""

from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

from data_engineering_core import read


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
        "://" in value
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
        },
    )

    if "level" in config:
        _validate_nonempty_string(config["level"], "logging.level")

    for namespace, level in config.get("levels", {}).items():
        _validate_nonempty_string(namespace, "logging namespace")

        if not isinstance(level, str):
            raise ValueError(
                f"Logging level for {namespace} must be str."
            )

        _validate_nonempty_string(level, f"logging.levels.{namespace}")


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