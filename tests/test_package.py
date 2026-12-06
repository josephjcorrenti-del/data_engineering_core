########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261129
# Description:         Tests for package installation and metadata.
#
########################################################################

from importlib.metadata import version


def test_package_import():
    import data_engineering_core

    assert data_engineering_core.__name__ == "data_engineering_core"


def test_package_version():
    assert version("data-engineering-core") == "0.1.0"
