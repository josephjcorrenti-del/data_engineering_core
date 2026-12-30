########################################################################
#
# Author:               jcorrenti
# Initialization Date:  20261214
# Description:          Application logging and operation instrumentation.
#
########################################################################

"""Provide structured application logging and operation instrumentation."""

import inspect
import json
import logging
import sys
import traceback

from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from functools import wraps
from pathlib import Path
from threading import RLock
from time import perf_counter
from typing import Any
from uuid import uuid4


_NAMESPACE = "data_engineering_core"

_state: ContextVar[dict[str, Any] | None] = ContextVar(
    "application_logging_state",
    default=None,
)

_lock = RLock()
_active_sessions = 0
_previous_level = None
_previous_propagate = None


def validate_level(level: str) -> int:
    """Resolve a native Python logging level."""
    levels = logging.getLevelNamesMapping()

    if level.upper() not in levels:
        raise ValueError(f"Unknown logging level: {level}")

    return levels[level.upper()]


def exception_details(error: BaseException) -> dict[str, Any]:
    """Serialize native exception information without sensitive contents."""
    return {
        "type": type(error).__name__,
        "stack_trace": [
            {
                "file": frame.filename,
                "line": frame.lineno,
                "function": frame.name,
            }
            for frame in traceback.extract_tb(error.__traceback__)
        ],
    }


class JsonFormatter(logging.Formatter):
    """Format application log records as JSON."""

    def format(self, record: logging.LogRecord) -> str:
        result = {
            "timestamp": datetime.fromtimestamp(
                record.created, UTC
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        state = _state.get()

        if state is not None:
            result.update(state["context"])

        for name in (
            "operation",
            "status",
            "duration_ms",
            "parameters",
        ):
            if hasattr(record, name):
                result[name] = getattr(record, name)

        if record.exc_info and record.exc_info[0]:
            result["exception"] = exception_details(
                record.exc_info[1]
            )

        return json.dumps(
            result,
            ensure_ascii=False,
            allow_nan=False,
        )


def log_path(
    config: dict[str, Any],
    metadata: dict[str, Any],
) -> Path:
    """Resolve an execution-specific log file location."""
    from data_engineering_core import location

    environment = config["environment"]

    directory = location.file(
        environment["storage_root"],
        environment["operations"]["logs"],
    )

    date = datetime.fromisoformat(
        metadata["start_time"]
    ).astimezone(UTC).strftime("%Y%m%d")

    return (
        Path(directory)
        / date
        / f'{metadata["execution_id"]}.jsonl'
    )


def _effective_level(
    name: str,
    settings: dict[str, Any],
) -> int:
    """Resolve the most specific configured logger level."""
    levels = settings.get("levels", {})

    while name:
        relative = name.removeprefix(_NAMESPACE + ".")

        if name in levels:
            return validate_level(levels[name])

        if relative in levels:
            return validate_level(levels[relative])

        name = name.rpartition(".")[0]

    return validate_level(settings.get("level", "INFO"))


def _report_logging_failure() -> None:
    """Report a secondary logging failure without exposing data."""
    try:
        print(
            "Application logging operation failed.",
            file=sys.stderr,
        )
    except Exception:
        pass


class _SessionHandler(logging.Handler):
    """Route records to the current execution's handlers."""

    def emit(self, record: logging.LogRecord) -> None:
        state = _state.get()

        if state is None:
            return

        if state["buffering"]:
            state["records"].append(record)
            return

        if record.levelno < _effective_level(
            record.name,
            state["settings"],
        ):
            return

        for handler in state["handlers"]:
            try:
                handler.handle(record)
            except Exception:
                _report_logging_failure()


_router = _SessionHandler()


def _attach_router() -> None:
    """Install the shared routing handler."""
    global _active_sessions
    global _previous_level
    global _previous_propagate

    logger = logging.getLogger(_NAMESPACE)

    with _lock:
        if _active_sessions == 0:
            _previous_level = logger.level
            _previous_propagate = logger.propagate

            logger.setLevel(1)
            logger.propagate = False
            logger.addHandler(_router)

        _active_sessions += 1


def _detach_router() -> None:
    """Restore logger settings after the final session."""
    global _active_sessions

    logger = logging.getLogger(_NAMESPACE)

    with _lock:
        _active_sessions -= 1

        if _active_sessions == 0:
            logger.removeHandler(_router)
            logger.setLevel(_previous_level)
            logger.propagate = _previous_propagate


def _execution_context(
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Select execution metadata suitable for log records."""
    return {
        name: metadata[name]
        for name in (
            "project",
            "pipeline",
            "environment",
            "batch_id",
            "correlation_id",
            "execution_id",
            "operation_id",
        )
        if name in metadata
    }


@contextmanager
def operation_context(operation_id: str):
    """Associate application logs with a processing operation."""
    state = _state.get()

    if state is None:
        yield
        return

    context = state["context"]
    previous = context.get("operation_id")
    context["operation_id"] = operation_id

    try:
        yield
    finally:
        context["operation_id"] = previous


@contextmanager
def session(
    config: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
):
    """Manage execution logging and release owned resources."""
    state = {
        "context": {},
        "settings": {},
        "handlers": [],
        "records": [],
        "buffering": True,
    }

    token = _state.set(state)
    _attach_router()

    try:
        if config is not None:
            configure(config, metadata)

        yield logging.getLogger(_NAMESPACE)

    finally:
        if state["buffering"]:
            try:
                configure({})
            except Exception:
                _report_logging_failure()

        for handler in state["handlers"]:
            try:
                handler.close()
            except Exception:
                _report_logging_failure()

        _state.reset(token)
        _detach_router()


def configure(
    config: dict[str, Any],
    metadata: dict[str, Any] | None = None,
) -> None:
    """Apply effective settings and replay preparation records."""
    state = _state.get()

    if state is None:
        raise RuntimeError("No active logging session.")

    if not state["buffering"]:
        raise RuntimeError("Logging session already configured.")

    settings = config.get("logging", {})

    metadata = metadata or {
        "batch_id": str(uuid4()),
        "correlation_id": None,
        "execution_id": str(uuid4()),
        "operation_id": None,
        "start_time": datetime.now(UTC).isoformat(),
    }

    validate_level(settings.get("level", "INFO"))

    for level in settings.get("levels", {}).values():
        validate_level(level)

    state["context"] = _execution_context(metadata)
    state["settings"] = settings

    formatter = JsonFormatter()

    if settings.get("console", True):
        state["handlers"].append(logging.StreamHandler())

    if settings.get("persistent", False):
        path = log_path(config, metadata)
        path.parent.mkdir(parents=True, exist_ok=True)

        state["handlers"].append(
            logging.FileHandler(
                path,
                mode="a",
                encoding="utf-8",
            )
        )

    for handler in state["handlers"]:
        handler.setFormatter(formatter)

    state["buffering"] = False

    records = state["records"]
    state["records"] = []

    for record in records:
        _router.emit(record)


_SENSITIVE_NAMES = (
    "password",
    "passwd",
    "secret",
    "token",
    "credential",
    "authorization",
    "api_key",
    "access_key",
    "private_key",
    "connection_string",
)


def _sensitive(name: str) -> bool:
    """Identify common sensitive parameter names."""
    name = name.casefold().replace("-", "_")

    return any(
        sensitive in name
        for sensitive in _SENSITIVE_NAMES
    )


def _safe_value(value: Any) -> Any:
    """Convert selected values without inspecting arbitrary objects."""
    if value is None or type(value) in (str, int, bool):
        return value

    if type(value) is float:
        if value != value or abs(value) == float("inf"):
            return "[non-finite number]"
        return value

    if isinstance(value, Path):
        return str(value)

    if type(value) in (list, tuple):
        return [_safe_value(item) for item in value]

    if type(value) is dict:
        return {
            key: (
                "[redacted]"
                if _sensitive(key)
                else _safe_value(item)
            )
            for key, item in value.items()
            if type(key) is str
        }

    return "[unsupported value]"


def _selected_parameters(
    signature,
    selected: tuple[str, ...],
    args: tuple,
    kwargs: dict,
) -> dict[str, Any]:
    """Capture only explicitly selected parameter values."""
    bound = signature.bind_partial(*args, **kwargs)
    bound.apply_defaults()

    result = {}

    for name in selected:
        if _sensitive(name):
            result[name] = "[redacted]"
            continue

        parts = name.split(".")

        if parts[0] not in bound.arguments:
            continue

        value = bound.arguments[parts[0]]

        for part in parts[1:]:
            if type(value) is not dict or part not in value:
                break

            value = value[part]

        else:
            result[name] = _safe_value(value)

    return result


def _emit(
    logger: logging.Logger,
    level: int,
    message: str,
    fields: dict[str, Any],
    *,
    exception: bool = False,
) -> None:
    """Prevent logging failures from changing processing outcomes."""
    try:
        logger.log(
            level,
            message,
            extra=fields,
            exc_info=exception,
        )
    except Exception:
        _report_logging_failure()


def instrument(
    *,
    parameters: tuple[str, ...] = (),
    level: int = logging.INFO,
):
    """Capture operation duration and selected input parameters."""

    def decorate(function):
        logger = logging.getLogger(function.__module__)
        signature = inspect.signature(function)

        operation = (
            function.__module__.removeprefix(
                _NAMESPACE + "."
            )
            + "."
            + function.__name__
        )

        @wraps(function)
        def wrapped(*args, **kwargs):
            start = perf_counter()

            fields = {"operation": operation}
            state = _state.get()

            if (
                parameters
                and state is not None
                and state["settings"].get(
                    "capture_parameters", False
                )
            ):
                try:
                    fields["parameters"] = _selected_parameters(
                        signature,
                        parameters,
                        args,
                        kwargs,
                    )
                except Exception:
                    _report_logging_failure()

            try:
                result = function(*args, **kwargs)

            except Exception:
                fields["status"] = "failed"
                fields["duration_ms"] = (
                    perf_counter() - start
                ) * 1000

                _emit(
                    logger,
                    logging.ERROR,
                    "Operation failed",
                    fields,
                    exception=True,
                )
                raise

            fields["status"] = "success"
            fields["duration_ms"] = (
                perf_counter() - start
            ) * 1000

            _emit(
                logger,
                level,
                "Operation completed",
                fields,
            )

            return result

        return wrapped

    return decorate
