########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Reusable Spark temporary view management.
#
########################################################################

"""Public interface for Spark temporary views."""

from typing import Any


def register(dataframe: Any, name: str) -> None:
    """Register a DataFrame as a named temporary Spark view."""
    dataframe.createOrReplaceTempView(name)
