########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Tests for Spark temporary view management.
#
########################################################################

"""Tests for Spark temporary view management."""

from unittest.mock import MagicMock

import pytest

from data_engineering_core import view


def test_register_view():
    dataframe = MagicMock()

    view.register(dataframe, "measurements")

    dataframe.createOrReplaceTempView.assert_called_once_with(
        "measurements"
    )


def test_registration_failure_propagates():
    dataframe = MagicMock()
    error = RuntimeError("View registration failed")
    dataframe.createOrReplaceTempView.side_effect = error

    with pytest.raises(RuntimeError) as caught:
        view.register(dataframe, "measurements")

    assert caught.value is error
