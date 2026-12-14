########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Reusable Spark temporary view management.
#
########################################################################

"""Public interface for Spark temporary views."""

from data_engineering_core.application_logging import instrument

from typing import Any


@instrument(parameters=('name',))
def register(dataframe: Any, name: str) -> None:
    """Register a DataFrame as a named temporary Spark view."""
    dataframe.createOrReplaceTempView(name)
