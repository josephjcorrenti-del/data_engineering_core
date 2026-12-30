########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Reusable Spark temporary view management.
#
########################################################################

"""Public interface for Spark temporary views."""

from data_engineering_core.application_logging import instrument

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any


@dataclass
class _ViewScope:
    """Track temporary views created by one managed scope."""

    spark: Any
    names: list[str] = field(default_factory=list)

    def cleanup(self, *, preserve_exception: bool) -> None:
        """Drop owned views in reverse order, attempting every drop."""
        first_error: Exception | None = None

        for name in reversed(self.names):
            try:
                self.spark.catalog.dropTempView(name)
            except Exception as error:
                if first_error is None:
                    first_error = error
                try:
                    logging.getLogger(__name__).error(
                        "Temporary view cleanup failed",
                        exc_info=True,
                    )
                except Exception:
                    # Reporting failures must not replace processing errors.
                    pass

        if first_error is not None and not preserve_exception:
            raise first_error


_active_scope: ContextVar[_ViewScope | None] = ContextVar(
    "data_engineering_core_view_scope",
    default=None,
)


@contextmanager
def scope(spark: Any) -> Iterator[None]:
    """Own temporary views until the consuming application exits the scope.

    Use the supplied Spark session throughout the scope. Consume lazy
    DataFrames before exit. Existing views are never replaced by managed
    registrations. Nested scopes within one execution context are rejected.
    """
    if _active_scope.get() is not None:
        raise RuntimeError("A managed temporary view scope is already active.")

    owner = _ViewScope(spark)
    token = _active_scope.set(owner)
    failed = False

    try:
        yield
    except BaseException:
        failed = True
        raise
    finally:
        try:
            owner.cleanup(preserve_exception=failed)
        finally:
            _active_scope.reset(token)


def validate_session(spark: Any) -> None:
    """Require the supplied session to match the active scope, if any."""
    owner = _active_scope.get()
    if owner is not None and spark is not owner.spark:
        raise ValueError("Spark session does not match the active view scope.")


@instrument(parameters=('name',))
def register(dataframe: Any, name: str) -> None:
    """Register a named view using the active lifecycle policy."""
    owner = _active_scope.get()
    if owner is None:
        dataframe.createOrReplaceTempView(name)
        return

    validate_session(dataframe.sparkSession)

    # Native createTempView rejects existing names atomically. Only
    # successfully registered views are owned and eligible for cleanup.
    dataframe.createTempView(name)
    owner.names.append(name)
